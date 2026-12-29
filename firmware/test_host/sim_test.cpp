// Host-side simulation tests for the AEGIS brake detector.
//
// Builds synthetic rides (physics of a motorcycle on slopes and in leaned turns,
// a randomly oriented sensor, LIS2DH12-like offset/noise/quantisation, engine
// vibration, potholes) and checks the detector's lamp decisions.
//
// Build:  zig c++ -std=c++17 -O2 -I../lib/brake_detector sim_test.cpp ../lib/brake_detector/brake_detector.cpp
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <random>
#include <string>
#include <vector>
#include "brake_detector.h"

using namespace aegis;

static const float FS = 200.0f;   // accelerometer output data rate (rev 4: NXP MMA8451Q)
static int g_failures = 0;
#define CHECK(cond, ...)                                                   \
    do {                                                                   \
        if (!(cond)) {                                                     \
            g_failures++;                                                  \
            std::printf("    FAIL: " __VA_ARGS__);                         \
            std::printf("\n");                                             \
        }                                                                  \
    } while (0)

// ------------------------------------------------------------ mounting rotation
struct Mat3 {
    float m[3][3];
    Vec3 mul(const Vec3& v) const {
        return {m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z, m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z,
                m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z};
    }
    Vec3 mulT(const Vec3& v) const {
        return {m[0][0] * v.x + m[1][0] * v.y + m[2][0] * v.z, m[0][1] * v.x + m[1][1] * v.y + m[2][1] * v.z,
                m[0][2] * v.x + m[1][2] * v.y + m[2][2] * v.z};
    }
};
// rows = sensor axes expressed in bike coordinates (so f_sensor = M * f_bike)
static Mat3 randomRotation(std::mt19937& rng) {
    std::normal_distribution<float> n(0, 1);
    Vec3 a(n(rng), n(rng), n(rng)), b(n(rng), n(rng), n(rng));
    Vec3 x = normalized(a), y = normalized(reject(b, x)), z = cross(x, y);
    return {{{x.x, x.y, x.z}, {y.x, y.y, y.z}, {z.x, z.y, z.z}}};
}
static Mat3 fromAxes(Vec3 x, Vec3 y) {
    x = normalized(x);
    y = normalized(reject(y, x));
    Vec3 z = cross(x, y);
    return {{{x.x, x.y, x.z}, {y.x, y.y, y.z}, {z.x, z.y, z.z}}};
}

// ------------------------------------------------------------ ride description
// All profiles are functions of time. a_long: kinematic acceleration along the
// path (negative = slowing). grade: road slope (rise/run). a_lat: centripetal.
struct Ride {
    float duration = 60;
    std::function<float(float)> a_long = [](float) { return 0.f; };
    std::function<float(float)> grade = [](float) { return 0.f; };
    std::function<float(float)> a_lat = [](float) { return 0.f; };
    std::function<bool(float)> rider_brake = [](float) { return false; };
    std::function<bool(float)> engine_brake_truth = [](float) { return false; };  // where the lamp SHOULD be on
    std::function<bool(float)> allowed_on = [](float) { return false; };         // where ON is acceptable
    float vibration = 1.5f;    // m/s^2 amplitude of engine vibration
    float road_noise = 0.35f;  // m/s^2 rms
    float pothole_rate = 0.f;  // per second
};

// smooth step 0->1 over [t0, t0+w]
static float ramp(float t, float t0, float w) {
    if (t <= t0) return 0;
    if (t >= t0 + w) return 1;
    float u = (t - t0) / w;
    return 0.5f - 0.5f * std::cos(3.14159265f * u);
}
// pulse of amplitude A from t0 to t1 with edge width w
static float pulse(float t, float t0, float t1, float A, float w) { return A * (ramp(t, t0, w) - ramp(t, t1, w)); }

struct Result {
    float on_time = 0, truth_time = 0, false_on = 0, missed = 0;
    std::vector<std::pair<float, float>> on_intervals;
    std::vector<float> onset_delay;   // per truth interval: time from truth start to lamp on (-1 = missed)
    std::vector<float> release_delay; // time from truth end to lamp off
    BrakeDetector det;
};

static std::function<void(float, const BrakeDetector&)> g_trace;  // optional per-sample hook for debugging

// A sensor: its mounting rotation and its zero-g offset (LIS2DH12 typ. +-40 mg),
// fixed for the life of the board.
struct Sensor {
    Mat3 M;
    Vec3 offset;
};
static Sensor makeSensor(const Mat3& M, std::mt19937& rng) {
    std::normal_distribution<float> gauss(0, 1);
    return {M, Vec3(0.35f * gauss(rng), 0.35f * gauss(rng), 0.35f * gauss(rng))};
}

static void simulate(const Ride& ride, const Sensor& sensor, BrakeDetector& det, Result& r, std::mt19937& rng,
                     float t_start = 0) {
    std::normal_distribution<float> gauss(0, 1);
    std::uniform_real_distribution<float> uni(0, 1);
    const Mat3& mount = sensor.M;
    const Vec3 offset = sensor.offset;
    // 4 mg/LSB at +-8 g: coarser than the rev 4 sensor (0.98 mg/LSB, 14-bit at +-8 g), so a conservative test
    const float lsb = 0.004f * kGravity, clip = 8.0f * kGravity;
    // engine vibration: two harmonics in fixed bike-frame directions, frequency drifting with "rpm"
    Vec3 vdir1 = normalized(Vec3(gauss(rng), gauss(rng), gauss(rng)));
    Vec3 vdir2 = normalized(Vec3(gauss(rng), gauss(rng), gauss(rng)));
    float phase1 = 0, phase2 = 0;
    float pothole_t = -1;
    bool lamp = false, truth_prev = false;
    float truth_start = 0, truth_end = -1;
    bool pending_onset = false, pending_release = false;
    float on_start = 0, rb_end = -10;
    const float dt = 1.0f / FS;
    for (float t = 0; t < ride.duration; t += dt) {
        float T = t + t_start;
        float aL = ride.a_long(t), aLat = ride.a_lat(t);
        float theta = std::atan(ride.grade(t)) - 0.006f * (-aL > 0 ? -aL : 0);  // fork dive ~0.35 deg per m/s^2
        float phi = std::atan2(aLat, kGravity);
        // bike axes in world (x fwd, y left, z up)
        Vec3 X(std::cos(theta), 0, std::sin(theta));
        Vec3 Y0(0, 1, 0), Z0(-std::sin(theta), 0, std::cos(theta));
        Vec3 Y = Y0 * std::cos(phi) + Z0 * std::sin(phi);
        Vec3 Z = Z0 * std::cos(phi) - Y0 * std::sin(phi);
        Vec3 fw(aL * std::cos(theta), -aLat, aL * std::sin(theta) + kGravity);
        Vec3 fb(dot(fw, X), dot(fw, Y), dot(fw, Z));
        // vibration (attenuated by the sensor's ODR/9 low-pass, ~44 Hz)
        float rpm_hz = 55 + 30 * std::sin(0.05f * T);
        phase1 += 2 * 3.14159265f * rpm_hz * dt;
        phase2 += 2 * 3.14159265f * 2 * rpm_hz * dt;
        float g1 = 1 / std::sqrt(1 + (rpm_hz / 44) * (rpm_hz / 44)), g2 = 1 / std::sqrt(1 + (2 * rpm_hz / 44) * (2 * rpm_hz / 44));
        fb += vdir1 * (ride.vibration * g1 * std::sin(phase1)) + vdir2 * (ride.vibration * 0.6f * g2 * std::sin(phase2));
        fb += Vec3(gauss(rng), gauss(rng), gauss(rng)) * ride.road_noise;
        // potholes: 60 ms half-sine, mostly vertical with a longitudinal kick
        if (ride.pothole_rate > 0 && pothole_t < 0 && uni(rng) < ride.pothole_rate * dt) pothole_t = 0;
        if (pothole_t >= 0) {
            float s = std::sin(3.14159265f * pothole_t / 0.06f);
            fb += Vec3(-3.0f * s, 0.5f * s, 9.0f * s);
            pothole_t += dt;
            if (pothole_t > 0.06f) pothole_t = -1;
        }
        Vec3 fs = mount.mul(fb) + offset;
        auto q = [&](float v) {
            v = v > clip ? clip : (v < -clip ? -clip : v);
            return std::round(v / lsb) * lsb;
        };
        fs = Vec3(q(fs.x), q(fs.y), q(fs.z));

        bool rb = ride.rider_brake(t);
        det.addSample(fs, rb && !lamp, lamp);
        bool new_lamp = det.lampRequest();
        if (g_trace) g_trace(t, det);
        bool truth = ride.engine_brake_truth(t);
        if (rb) rb_end = t;
        bool allowed = ride.allowed_on(t) || rb || (t - rb_end) < 1.5f;   // release tail after rider braking
        if (new_lamp) r.on_time += dt;
        if (truth) r.truth_time += dt;
        // false-on: lamp on where it is neither needed nor allowed, beyond a short release tail
        if (new_lamp && !truth && !allowed && (truth_end < 0 || t - truth_end > 1.5f)) r.false_on += dt;
        if (truth && !truth_prev) {
            truth_start = t;
            pending_onset = true;
            if (new_lamp) {   // already on (e.g. rider braking first)
                r.onset_delay.push_back(0);
                pending_onset = false;
            }
        }
        if (!truth && truth_prev) {
            truth_end = t;
            if (pending_onset) {
                r.onset_delay.push_back(-1);
                pending_onset = false;
            }
            pending_release = new_lamp;
            if (!new_lamp) r.release_delay.push_back(0);
        }
        if (new_lamp && !lamp) {
            on_start = t;
            if (pending_onset && truth) {
                r.onset_delay.push_back(t - truth_start);
                pending_onset = false;
            }
        }
        if (!new_lamp && lamp) {
            r.on_intervals.push_back({on_start, t});
            if (pending_release) {
                r.release_delay.push_back(t - truth_end);
                pending_release = false;
            }
        }
        lamp = new_lamp;
        truth_prev = truth;
    }
    if (lamp) r.on_intervals.push_back({on_start, ride.duration});
}

// ------------------------------------------------------------ reusable ride pieces
// Startup still period, then a calibration phase with three normal rider stops.
struct Seg {
    float t0, t1, a;
    bool rider;
    bool truth;
};

static Ride rideFromSegments(const std::vector<Seg>& segs, float dur, float edge = 0.3f) {
    Ride r;
    r.duration = dur;
    r.a_long = [segs, edge](float t) {
        float a = 0;
        for (auto& s : segs) a += pulse(t, s.t0, s.t1, s.a, edge);
        return a;
    };
    r.rider_brake = [segs](float t) {
        for (auto& s : segs)
            if (s.rider && t >= s.t0 && t <= s.t1 + 0.2f) return true;
        return false;
    };
    r.engine_brake_truth = [segs, edge](float t) {
        for (auto& s : segs)
            if (s.truth && t >= s.t0 + edge * 0.5f && t <= s.t1 + edge * 0.5f) return true;
        return false;
    };
    return r;
}

static std::vector<Seg> calibrationStops(float t) {
    // three ordinary stops with the brake lever (sets the forward axis and its sign)
    return {{t, t + 2.5f, -3.0f, true, false}, {t + 10, t + 12, -2.5f, true, false}, {t + 20, t + 22.5f, -3.5f, true, false}};
}

static void summarize(const char* name, const Result& r) {
    float worst_on = 0, worst_off = 0;
    int missed = 0;
    for (float d : r.onset_delay) {
        if (d < 0) missed++;
        else if (d > worst_on) worst_on = d;
    }
    for (float d : r.release_delay)
        if (d > worst_off) worst_off = d;
    std::printf("  %-34s on=%5.1fs truth=%5.1fs false-on=%5.2fs events=%zu missed=%d worst-onset=%.2fs worst-release=%.2fs\n",
                name, r.on_time, r.truth_time, r.false_on, r.onset_delay.size(), missed, worst_on, worst_off);
}

// ------------------------------------------------------------ tests

// 1) Many random mountings: learn forward from rider braking, then detect engine braking.
static void testRandomMountings() {
    std::printf("[random mountings]\n");
    std::mt19937 rng(1234);
    float worst_axis = 0, worst_onset = 0, worst_release = 0, total_false = 0;
    int missed = 0, n = 40, uncal = 0;
    for (int i = 0; i < n; i++) {
        Mat3 R = randomRotation(rng);
        if (i == 0) R = fromAxes(Vec3(1, 0, 0), Vec3(0, 1, 0));    // flat, +X forward
        if (i == 1) R = fromAxes(Vec3(0, 0, 1), Vec3(0, 1, 0));    // standing vertical
        if (i == 2) R = fromAxes(Vec3(-1, 0, 0), Vec3(0, -1, 0));  // upside down, reversed
        Sensor M = makeSensor(R, rng);
        std::vector<Seg> segs = calibrationStops(8);
        // engine-braking events of various strengths, then gentle coasting that must stay dark
        float t = 40;
        for (float a : {-1.8f, -2.5f, -1.6f, -3.0f, -2.0f}) {
            segs.push_back({t, t + 3.0f, a, false, true});
            t += 9;
        }
        segs.push_back({t, t + 4, -0.4f, false, false});   // coasting with the clutch in
        segs.push_back({t + 8, t + 12, +2.0f, false, false});  // accelerating
        Ride ride = rideFromSegments(segs, t + 20);
        ride.grade = [](float t) { return 0.04f * std::sin(t / 23.0f); };   // rolling hills, +-4 %
        ride.a_lat = [](float t) { return (t > 30 && t < 36) ? 6.0f * ramp(t, 30, 1) * (1 - ramp(t, 35, 1)) : 0.f; };
        ride.pothole_rate = 0.05f;
        BrakeDetector det;
        Result r;
        simulate(ride, M, det, r, rng);
        Vec3 true_fwd = M.M.mul(Vec3(1, 0, 0));
        if (det.telemetry().cal != CalState::Ready) {
            uncal++;
            continue;
        }
        float ang = angleDeg(det.forwardAxis(), true_fwd);
        if (ang > worst_axis) worst_axis = ang;
        for (float d : r.onset_delay) {
            if (d < 0) missed++;
            else if (d > worst_onset) worst_onset = d;
        }
        for (float d : r.release_delay)
            if (d > worst_release) worst_release = d;
        total_false += r.false_on;
        if (r.false_on > 0.2f) {
            std::printf("    ride %d false-on %.2f s, intervals:", i, r.false_on);
            for (auto& iv : r.on_intervals) std::printf(" [%.1f-%.1f]", iv.first, iv.second);
            std::printf(" timeouts=%u rejected=%u remounts=%u\n", det.telemetry().timeouts, det.telemetry().rejected_slow, det.telemetry().remounts);
        }
    }
    std::printf("  %d mountings: uncalibrated=%d, worst forward-axis error=%.1f deg, missed events=%d,\n"
                "  worst onset delay=%.2f s, worst release delay=%.2f s, total false-on=%.2f s\n",
                n, uncal, worst_axis, missed, worst_onset, worst_release, total_false);
    CHECK(uncal == 0, "%d rides never calibrated", uncal);
    CHECK(worst_axis < 10, "forward axis error %.1f deg", worst_axis);
    CHECK(missed == 0, "%d engine-braking events missed", missed);
    CHECK(worst_onset < 0.8f, "onset delay %.2f s", worst_onset);
    CHECK(worst_release < 1.5f, "release delay %.2f s", worst_release);
    CHECK(total_false < 1.0f, "false-on total %.2f s", total_false);   // release tails only, over ~70 min of riding
}

// helper: a calibrated detector for a given mounting (runs the calibration ride)
static void calibrate(BrakeDetector& det, const Sensor& M, std::mt19937& rng) {
    Ride cal = rideFromSegments(calibrationStops(6), 32);
    Result r;
    simulate(cal, M, det, r, rng);
}

// 2) Things that must NOT light the lamp.
static void testRejections() {
    std::printf("[must stay dark]\n");
    std::mt19937 rng(99);
    Sensor M = makeSensor(randomRotation(rng), rng);
    struct Case {
        const char* name;
        Ride ride;
    };
    std::vector<Case> cases;
    {   // entering a steep 15 % downhill over 6 s at constant speed
        Ride r;
        r.duration = 60;
        r.grade = [](float t) { return -0.15f * ramp(t, 10, 6); };
        cases.push_back({"15% downhill entry", r});
    }
    {   // cresting from 10 % uphill to 10 % downhill over 4 s
        Ride r;
        r.duration = 40;
        r.grade = [](float t) { return 0.10f - 0.20f * ramp(t, 10, 4); };
        cases.push_back({"hill crest +10% -> -10%", r});
    }
    {   // hard cornering, 45 deg lean, constant speed
        Ride r;
        r.duration = 40;
        r.a_lat = [](float t) { return 9.8f * (ramp(t, 5, 1.5f) - ramp(t, 20, 1.5f)); };
        cases.push_back({"45 deg lean corner", r});
    }
    {   // quick upshifts: 0.2 s of -1.5 m/s^2 between accelerations
        std::vector<Seg> s;
        for (int i = 0; i < 6; i++) {
            float t = 5 + i * 4;
            s.push_back({t, t + 2.5f, +2.5f, false, false});
            s.push_back({t + 2.6f, t + 2.8f, -1.5f, false, false});
        }
        Ride r = rideFromSegments(s, 35, 0.08f);
        cases.push_back({"upshift transients", r});
    }
    {   // rough road with frequent potholes
        Ride r;
        r.duration = 60;
        r.pothole_rate = 1.0f;
        r.road_noise = 0.8f;
        r.vibration = 3.0f;
        cases.push_back({"potholes + rough road", r});
    }
    {   // gentle closed-throttle coast (0.5 m/s^2) - below the release threshold
        Ride r = rideFromSegments({{5, 25, -0.5f, false, false}}, 30, 1.0f);
        cases.push_back({"gentle coast 0.5 m/s^2", r});
    }
    for (auto& c : cases) {
        BrakeDetector det;
        calibrate(det, M, rng);
        Result r;
        simulate(c.ride, M, det, r, rng);
        summarize(c.name, r);
        CHECK(r.on_time < 0.05f, "%s: lamp on for %.2f s", c.name, r.on_time);
    }
}

// 3) Things that MUST light the lamp, with timing.
static void testDetections() {
    std::printf("[must light]\n");
    std::mt19937 rng(7);
    Sensor M = makeSensor(randomRotation(rng), rng);
    struct Case {
        const char* name;
        Ride ride;
        float max_onset;
    };
    std::vector<Case> cases;
    cases.push_back({"engine brake 1.6 m/s^2, 3 s", rideFromSegments({{5, 8, -1.6f, false, true}}, 15), 0.8f});
    cases.push_back({"engine brake 3.0 m/s^2, 2 s", rideFromSegments({{5, 7, -3.0f, false, true}}, 15), 0.6f});
    {
        Ride r = rideFromSegments({{8, 11, -2.0f, false, true}}, 20);
        r.grade = [](float) { return -0.08f; };   // on an 8 % downhill
        cases.push_back({"engine brake on 8% downhill", r, 0.8f});
    }
    {
        Ride r = rideFromSegments({{8, 11, -2.0f, false, true}}, 20);
        r.a_lat = [](float) { return 5.0f; };    // while leaned ~27 deg
        cases.push_back({"engine brake mid-corner", r, 0.8f});
    }
    {
        Ride r = rideFromSegments({{8, 18, -1.8f, false, true}}, 25);
        r.vibration = 3.0f;
        r.pothole_rate = 0.3f;
        cases.push_back({"long 10 s engine brake, rough", r, 0.8f});
    }
    for (auto& c : cases) {
        BrakeDetector det;
        calibrate(det, M, rng);
        Result r;
        simulate(c.ride, M, det, r, rng);
        summarize(c.name, r);
        {
            const Telemetry& tm = det.telemetry();
            std::printf("    cal=%d remounts=%u bias=%.2f rejected_slow=%u triggers=%u timeouts=%u\n", (int)tm.cal,
                        tm.remounts, tm.bias, tm.rejected_slow, tm.triggers, tm.timeouts);
        }
        bool ok = !r.onset_delay.empty();
        for (float d : r.onset_delay) ok = ok && d >= 0 && d <= c.max_onset;
        CHECK(ok, "%s: onset delays not within %.2f s", c.name, c.max_onset);
        CHECK(r.false_on < 0.2f, "%s: false-on %.2f s", c.name, r.false_on);
        for (float d : r.release_delay) CHECK(d < 1.5f, "%s: release %.2f s", c.name, d);
    }
}

// 4) Max on-time and re-baselining.
static void testMaxOn() {
    std::printf("[max on-time]\n");
    std::mt19937 rng(5);
    Sensor M = makeSensor(randomRotation(rng), rng);
    BrakeDetector det;
    calibrate(det, M, rng);
    Ride r = rideFromSegments({{5, 45, -1.6f, false, true}}, 50);
    Result res;
    simulate(r, M, det, res, rng);
    std::printf("  steady 1.6 m/s^2 for 40 s: lamp on %.1f s in %zu interval(s), timeouts=%u\n", res.on_time,
                res.on_intervals.size(), det.telemetry().timeouts);
    CHECK(det.telemetry().timeouts >= 1, "max_on_s never expired");
    CHECK(res.on_time < 17.0f, "lamp on %.1f s", res.on_time);
}

// 5) Remounted board: the old axis is wrong; learning must recover and stay dark meanwhile.
static void testRemount() {
    std::printf("[remount]\n");
    std::mt19937 rng(77);
    Sensor M1 = makeSensor(randomRotation(rng), rng);
    Sensor M2 = M1;
    M2.M = randomRotation(rng);   // same board, remounted
    BrakeDetector det;
    calibrate(det, M1, rng);
    Vec3 before = det.forwardAxis();
    // new mounting: rider stops, then engine braking
    std::vector<Seg> segs = calibrationStops(6);
    std::vector<Seg> more = calibrationStops(36);
    segs.insert(segs.end(), more.begin(), more.end());
    segs.push_back({70, 73, -2.0f, false, true});
    Ride ride = rideFromSegments(segs, 80);
    Result r;
    simulate(ride, M2, det, r, rng);
    float err = angleDeg(det.forwardAxis(), M2.M.mul(Vec3(1, 0, 0)));
    std::printf("  axis before %.0f deg off, after re-learning %.1f deg off, cal=%d\n",
                angleDeg(before, M2.M.mul(Vec3(1, 0, 0))), err, (int)det.telemetry().cal);
    CHECK(det.telemetry().cal == CalState::Ready, "not re-calibrated");
    CHECK(err < 10, "re-learned axis error %.1f deg", err);
    CHECK(!r.onset_delay.empty() && r.onset_delay.back() >= 0, "final engine-brake event missed");
}

// 6) Before any rider braking has been seen, the lamp must never be driven.
static void testUncalibratedStaysDark() {
    std::printf("[uncalibrated]\n");
    std::mt19937 rng(3);
    Sensor M = makeSensor(randomRotation(rng), rng);
    BrakeDetector det;
    Ride r = rideFromSegments({{5, 8, -2.5f, false, false}, {12, 15, -3.0f, false, false}}, 20);
    Result res;
    simulate(r, M, det, res, rng);
    std::printf("  engine braking before calibration: lamp on %.2f s, cal=%d\n", res.on_time, (int)det.telemetry().cal);
    CHECK(res.on_time == 0, "lamp driven while uncalibrated");
}

// 7) Holding the brake at a standstill gives no deceleration. It must neither
//    teach a forward axis nor disturb one already learned, on flat ground or on a hill.
static Ride stopAndHold(float t0, float decel, float hold, float grade, float dur) {
    Ride r;
    r.duration = dur;
    r.a_long = [=](float t) { return pulse(t, t0, t0 + 2.5f, decel, 0.3f); };
    r.rider_brake = [=](float t) { return t >= t0 && t <= t0 + 2.5f + hold; };
    r.grade = [=](float t) { return grade * ramp(t, t0 - 6, 3); };   // ride onto the slope, then stop on it
    return r;
}
static void testBrakeHeldAtStop() {
    std::printf("[brake held at a stop]\n");
    for (float grade : {0.0f, 0.10f, -0.10f, 0.15f, -0.15f}) {
        std::mt19937 rng(500 + (int)(grade * 100));
        Sensor M = makeSensor(randomRotation(rng), rng);
        const Vec3 truth = M.M.mul(Vec3(1, 0, 0));

        // a) uncalibrated: three brake holds at a dead stop (no stopping decel at all) must not calibrate
        BrakeDetector fresh;
        Result r0;
        Ride holds = stopAndHold(10, 0.0f, 20, grade, 40);
        for (int i = 0; i < 3; i++) simulate(holds, M, fresh, r0, rng);
        CHECK(fresh.telemetry().cal != CalState::Ready, "grade %.2f: calibrated from standstill brake holds", grade);

        // b) ordinary stops that end in a 20 s brake hold must give the same axis as the same stops without the hold
        std::mt19937 rng2 = rng;
        BrakeDetector ref;
        calibrate(ref, M, rng2);
        Result rr;
        for (int i = 0; i < 4; i++) simulate(stopAndHold(10, -2.5f, 0, grade, 40), M, ref, rr, rng2);
        const float ref_err = angleDeg(ref.forwardAxis(), truth);
        BrakeDetector det;
        calibrate(det, M, rng);
        const float before = angleDeg(det.forwardAxis(), truth);
        const int cal_before = (int)det.telemetry().cal;
        Result r;
        for (int i = 0; i < 4; i++) simulate(stopAndHold(10, -2.5f, 20, grade, 40), M, det, r, rng);
        const float after = angleDeg(det.forwardAxis(), truth);
        // lamp time outside each stop's own deceleration (the switch already lights the lamp there; harmless)
        float late_on = 0;
        for (auto& iv : r.on_intervals) late_on += std::max(0.0f, iv.second - std::max(iv.first, 10 + 2.5f + 0.8f));
        std::printf("  grade %+4.0f %%: holds-only cal=%d, cal before=%d, axis %.1f -> %.1f deg, remounts %u, lamp on during holds %.2f s\n",
                    grade * 100, (int)fresh.telemetry().cal, cal_before, before, after, det.telemetry().remounts, late_on + r0.on_time);
        CHECK(det.telemetry().cal == CalState::Ready, "grade %.2f: lost calibration", grade);
        std::printf("    same stops without the hold: %.1f deg\n", ref_err);
        CHECK(after < ref_err + 2.0f, "grade %.2f: the hold moved the axis (%.1f vs %.1f deg)", grade, after, ref_err);
        CHECK(late_on + r0.on_time == 0, "grade %.2f: lamp driven while stopped", grade);
    }
}

int main() {
    testRandomMountings();
    testRejections();
    testDetections();
    testMaxOn();
    testRemount();
    testUncalibratedStaysDark();
    testBrakeHeldAtStop();
    std::printf(g_failures ? "\n%d CHECK(S) FAILED\n" : "\nALL TESTS PASSED\n", g_failures);
    return g_failures ? 1 : 0;
}
