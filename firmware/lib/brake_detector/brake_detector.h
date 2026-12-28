// AEGIS engine-braking detector.
//
// Turns raw 3-axis accelerometer samples (any mounting orientation) into a
// "light the brake lamp" decision. Pure C++, no hardware access: the firmware
// feeds it samples, and the host test feeds it simulated rides.
//
// How it works (see firmware/README.md for the reasoning and sources):
//   1. Each axis is low-pass filtered (2nd-order Butterworth, ~2 Hz) to remove
//      engine vibration and road noise, then decimated to a 50 Hz logic rate.
//   2. "Up" is learned from gravity whenever the signal is steady (stopped or
//      cruising at constant speed), so the board can be mounted at any angle.
//   3. "Forward" is learned from the rider's own braking: while the brake wire
//      is high (and AEGIS is not the one driving it), the deceleration vector
//      points backwards. This fixes both the axis and its sign, the classic
//      failure of orientation auto-calibration.
//   4. Longitudinal deceleration = -(specific force . forward), minus a slowly
//      tracked bias that absorbs road grade and accelerometer offset.
//   5. Hysteresis per UN R13-H regenerative-braking rules: ON at >= 1.3 m/s^2,
//      OFF below 0.7 m/s^2, with confirm timers, a fast-onset gate (closing the
//      throttle is abrupt, cresting a hill is not), and a maximum on-time.
#pragma once
#include <cstdint>
#include "vec3.h"

namespace aegis {

constexpr float kGravity = 9.80665f;

struct DetectorConfig {
    float sample_hz = 200.0f;         // accelerometer output data rate (rev 4 accelerometer at 200 Hz)
    float logic_hz = 50.0f;           // decision rate after decimation
    float lpf_hz = 2.0f;              // per-axis low-pass corner

    float on_mps2 = 1.3f;             // light the lamp at or above this deceleration
    float off_mps2 = 0.7f;            // ...and release it below this
    float on_confirm_s = 0.25f;       // deceleration must hold this long to switch on
    float off_confirm_s = 0.40f;      // and stay low this long to switch off
    float min_on_s = 1.0f;            // shortest lamp pulse
    float max_on_s = 15.0f;           // longest continuous lamp; then re-baseline
    float onset_window_s = 0.8f;      // max time to rise from OFF to ON level (rejects slopes, crests)

    float slope_tau_s = 8.0f;         // bias tracking while moving, lamp off
    float steady_tau_s = 1.0f;        // bias tracking when the signal is steady
    float bias_limit_mps2 = 3.0f;     // ~17 % grade plus sensor offset
    float accel_hold_s = 10.0f;       // steady apparent acceleration this long = an uphill grade

    float steady_window_s = 1.5f;     // window for the steady-signal test
    float steady_tol_mps2 = 0.15f;    // max deviation inside that window
    float steady_g_tol_mps2 = 0.25f;  // | |f| - learned g | allowed while steady (rejects constant acceleration)
    float corner_inhibit_mps2 = 3.0f; // no new trigger while |f| exceeds g by this (hard lean, big bump)

    float learn_min_mps2 = 1.2f;      // rider braking samples used for learning
    float learn_required_s = 2.0f;    // total strong-braking time before forward is trusted
    float learn_consistency = 0.85f;  // |sum of directions| / sum of magnitudes
    float relearn_angle_deg = 35.0f;  // braking this far off the learned axis counts as disagreement
    int relearn_events = 3;           // consecutive disagreements before re-learning (remounted board)
    float up_tau_s = 300.0f;          // slow refinement of "up" (seconds of steady time)
    float remount_angle_deg = 25.0f;  // steady gravity this far from "up"...
    float remount_time_s = 3.0f;      // ...for this long means the board was moved: re-learn everything
    float gref_max_age_s = 20.0f;     // gravity reference must be this fresh to learn from braking

    bool enabled = true;
};

// Learned mounting calibration; plain data so it can be stored in flash as a blob.
struct Calibration {
    static constexpr uint32_t kMagic = 0xAE615CA1u;
    static constexpr uint32_t kVersion = 2;
    uint32_t magic = kMagic;
    uint32_t version = kVersion;
    Vec3 up{0, 0, 1};        // unit vector, sensor frame, opposite to gravity
    uint8_t up_valid = 0;
    uint8_t fwd_valid = 0;
    uint8_t fwd_manual = 0;  // set by the console, never overwritten by learning
    uint8_t reserved = 0;
    Vec3 fwd_sum{0, 0, 0};   // sum of (unit forward * magnitude * dt) from rider braking
    float fwd_abs = 0;       // sum of (magnitude * dt)
    float fwd_time = 0;      // seconds of strong braking accumulated
    uint32_t brake_events = 0;
    float g_mag = 0;         // |gravity| as this sensor reads it (includes zero-g offset); 0 = unknown
};

enum class LampState : uint8_t { Off = 0, On = 1 };
enum class CalState : uint8_t { NeedUp = 0, NeedForward = 1, Ready = 2 };

struct Telemetry {
    Vec3 f;                  // filtered specific force, sensor frame, m/s^2
    float decel = 0;         // bias-corrected longitudinal deceleration (positive = slowing)
    float decel_raw = 0;     // before bias correction
    float bias = 0;          // grade + offset estimate
    float excess = 0;        // |f| - g
    bool steady = false;
    LampState state = LampState::Off;
    CalState cal = CalState::NeedUp;
    uint32_t triggers = 0;   // lamp activations since reset
    uint32_t timeouts = 0;   // max_on_s expiries
    uint32_t rejected_slow = 0;  // threshold crossings rejected by the onset gate
    uint32_t remounts = 0;       // re-learns caused by a moved board
    float learn_progress = 0;    // 0..1 toward a trusted forward axis
};

class Biquad {
public:
    void setLowpass(float fc, float fs);
    float step(float x);
    void prime(float x);
private:
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
};

class BrakeDetector {
public:
    explicit BrakeDetector(const DetectorConfig& cfg = DetectorConfig());

    void setConfig(const DetectorConfig& cfg);   // keeps calibration, resets filters and state
    const DetectorConfig& config() const { return cfg_; }

    void setCalibration(const Calibration& cal);
    const Calibration& calibration() const { return cal_; }
    void clearCalibration();
    // Fix the forward axis by hand (sensor frame), e.g. "the board's +X points forward".
    void setManualForward(const Vec3& fwd_sensor);
    bool calibrationDirty() const { return dirty_; }
    void clearDirty() { dirty_ = false; }

    // One accelerometer sample (specific force, m/s^2, sensor frame) at sample_hz.
    // riderBrake: the brake wire is high and AEGIS is not driving it.
    // lampDriven: AEGIS is currently driving the lamp.
    void addSample(const Vec3& a, bool riderBrake, bool lampDriven);

    bool lampRequest() const { return tel_.state == LampState::On; }
    const Telemetry& telemetry() const { return tel_; }
    Vec3 forwardAxis() const;   // unit, sensor frame (valid when cal == Ready)
    Vec3 upAxis() const { return cal_.up; }

private:
    void logicTick(const Vec3& f, bool riderBrake, bool lampDriven);
    void updateSteady(const Vec3& f);
    void learnForward(const Vec3& f, bool riderBrake, bool lampDriven);
    void finishBrakeEvent();
    void updateCalState();

    DetectorConfig cfg_;
    Calibration cal_;
    Telemetry tel_;
    Biquad lpf_[3];
    bool primed_ = false;
    int decim_ = 8, decim_count_ = 0;
    float dt_ = 0.02f;
    double now_ = 0;
    bool dirty_ = false;

    // steady-signal window
    static constexpr int kMaxWin = 200;
    Vec3 win_[kMaxWin];
    int win_len_ = 75, win_pos_ = 0, win_fill_ = 0;
    Vec3 win_mean_;
    float steady_time_ = 0;
    float remount_time_ = 0;

    // gravity reference for learning
    Vec3 gref_;
    float gref_age_ = 1e9f;
    Vec3 up_saved_;

    // brake-event accumulation for forward learning
    bool in_event_ = false;
    Vec3 ev_sum_;
    float ev_abs_ = 0, ev_time_ = 0;
    int disagree_ = 0;

    // lamp state machine
    float on_timer_ = 0, off_timer_ = 0, on_time_ = 0;
    bool rejected_latched_ = false;
    float neg_hold_ = 0;        // time spent steady with an apparent acceleration
    static constexpr int kMaxHist = 100;
    float hist_[kMaxHist] = {};
    int hist_len_ = 53, hist_pos_ = 0, hist_fill_ = 0;
};

}  // namespace aegis
