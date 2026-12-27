#include "brake_detector.h"

namespace aegis {

// ---------------------------------------------------------------- Biquad

void Biquad::setLowpass(float fc, float fs) {
    // 2nd-order Butterworth via the bilinear transform.
    const float k = std::tan(3.14159265f * fc / fs);
    const float k2 = k * k;
    const float r2 = 1.41421356f;
    const float n = 1.0f / (1.0f + r2 * k + k2);
    b0 = k2 * n;
    b1 = 2.0f * b0;
    b2 = b0;
    a1 = 2.0f * (k2 - 1.0f) * n;
    a2 = (1.0f - r2 * k + k2) * n;
    z1 = z2 = 0;
}

float Biquad::step(float x) {
    // transposed direct form II
    const float y = b0 * x + z1;
    z1 = b1 * x - a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
}

void Biquad::prime(float x) {
    // Set the state to the steady-state response to a constant input x.
    // y = x at DC (unity gain); solve the TDF-II state equations for y = x.
    z2 = b2 * x - a2 * x;
    z1 = b1 * x - a1 * x + z2;
}

// ---------------------------------------------------------------- detector

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

BrakeDetector::BrakeDetector(const DetectorConfig& cfg) { setConfig(cfg); }

void BrakeDetector::setConfig(const DetectorConfig& cfg) {
    cfg_ = cfg;
    for (auto& f : lpf_) f.setLowpass(cfg_.lpf_hz, cfg_.sample_hz);
    primed_ = false;
    decim_ = static_cast<int>(cfg_.sample_hz / cfg_.logic_hz + 0.5f);
    if (decim_ < 1) decim_ = 1;
    decim_count_ = 0;
    dt_ = decim_ / cfg_.sample_hz;
    win_len_ = static_cast<int>(cfg_.steady_window_s / dt_ + 0.5f);
    if (win_len_ < 5) win_len_ = 5;
    if (win_len_ > kMaxWin) win_len_ = kMaxWin;
    win_pos_ = win_fill_ = 0;
    steady_time_ = 0;
    gref_age_ = 1e9f;
    in_event_ = false;
    ev_sum_ = Vec3();
    ev_abs_ = ev_time_ = 0;
    on_timer_ = off_timer_ = on_time_ = 0;
    neg_hold_ = 0;
    hist_len_ = static_cast<int>((cfg_.onset_window_s + cfg_.on_confirm_s) / dt_ + 0.5f);
    if (hist_len_ < 2) hist_len_ = 2;
    if (hist_len_ > kMaxHist) hist_len_ = kMaxHist;
    hist_pos_ = hist_fill_ = 0;
    tel_.state = LampState::Off;
    tel_.bias = 0;
    updateCalState();
}

void BrakeDetector::setCalibration(const Calibration& cal) {
    if (cal.magic != Calibration::kMagic || cal.version != Calibration::kVersion) return;
    cal_ = cal;
    cal_.up = normalized(cal_.up);
    up_saved_ = cal_.up;
    updateCalState();
}

void BrakeDetector::clearCalibration() {
    cal_ = Calibration();
    disagree_ = 0;
    dirty_ = true;
    tel_.state = LampState::Off;
    updateCalState();
}

void BrakeDetector::setManualForward(const Vec3& fwd_sensor) {
    cal_.fwd_sum = normalized(fwd_sensor, Vec3(1, 0, 0)) * 100.0f;
    cal_.fwd_abs = 100.0f;
    cal_.fwd_time = 100.0f;
    cal_.fwd_valid = 1;
    cal_.fwd_manual = 1;
    dirty_ = true;
    updateCalState();
}

Vec3 BrakeDetector::forwardAxis() const {
    return normalized(reject(cal_.fwd_sum, cal_.up), Vec3(1, 0, 0));
}

void BrakeDetector::updateCalState() {
    if (!cal_.up_valid) tel_.cal = CalState::NeedUp;
    else if (!cal_.fwd_valid) tel_.cal = CalState::NeedForward;
    else tel_.cal = CalState::Ready;
    float p = cal_.fwd_time / cfg_.learn_required_s;
    tel_.learn_progress = cal_.fwd_valid ? 1.0f : clampf(p, 0, 0.99f);
}

void BrakeDetector::addSample(const Vec3& a, bool riderBrake, bool lampDriven) {
    if (!primed_) {
        lpf_[0].prime(a.x);
        lpf_[1].prime(a.y);
        lpf_[2].prime(a.z);
        primed_ = true;
    }
    Vec3 f(lpf_[0].step(a.x), lpf_[1].step(a.y), lpf_[2].step(a.z));
    if (++decim_count_ >= decim_) {
        decim_count_ = 0;
        logicTick(f, riderBrake, lampDriven);
    }
}

void BrakeDetector::updateSteady(const Vec3& f) {
    win_[win_pos_] = f;
    win_pos_ = (win_pos_ + 1) % win_len_;
    if (win_fill_ < win_len_) win_fill_++;
    Vec3 mean;
    for (int i = 0; i < win_fill_; i++) mean += win_[i];
    mean = mean / static_cast<float>(win_fill_);
    float maxdev = 0;
    for (int i = 0; i < win_fill_; i++) {
        float d = norm(win_[i] - mean);
        if (d > maxdev) maxdev = d;
    }
    win_mean_ = mean;
    // Before this sensor's own |g| is known, accept a wide band (zero-g offsets
    // can be ~0.7 m/s^2); afterwards a tight band rejects constant acceleration.
    const float gm = cal_.g_mag > 0 ? cal_.g_mag : kGravity;
    const float tol = cal_.g_mag > 0 ? cfg_.steady_g_tol_mps2 : 1.5f;
    tel_.steady = win_fill_ == win_len_ && maxdev < cfg_.steady_tol_mps2 && std::fabs(norm(mean) - gm) < tol;
    steady_time_ = tel_.steady ? steady_time_ + dt_ : 0;
}

void BrakeDetector::logicTick(const Vec3& f, bool riderBrake, bool lampDriven) {
    now_ += dt_;
    tel_.f = f;
    tel_.excess = norm(f) - (cal_.g_mag > 0 ? cal_.g_mag : kGravity);
    updateSteady(f);

    // ---- "up" from gravity while the signal is steady
    if (tel_.steady) {
        gref_ = win_mean_;
        gref_age_ = 0;
        Vec3 g = normalized(win_mean_);
        if (!cal_.up_valid) {
            if (steady_time_ >= 0.5f) {   // window is already 1.5 s of steady data
                cal_.up = g;
                cal_.up_valid = 1;
                cal_.g_mag = norm(win_mean_);
                up_saved_ = g;
                dirty_ = true;
            }
        } else if (angleDeg(g, cal_.up) > cfg_.remount_angle_deg) {
            // Gravity is far from where it used to be while the bike is steady: no road
            // is that steep, so the board has been moved. Start the calibration again.
            remount_time_ += dt_;
            if (remount_time_ >= cfg_.remount_time_s) {
                Calibration fresh;
                fresh.up = g;
                fresh.up_valid = 1;
                fresh.g_mag = norm(win_mean_);
                fresh.brake_events = cal_.brake_events;
                cal_ = fresh;
                up_saved_ = g;
                disagree_ = 0;
                remount_time_ = 0;
                tel_.remounts++;
                tel_.state = LampState::Off;
                dirty_ = true;
            }
        } else {
            remount_time_ = 0;
            cal_.g_mag += (norm(win_mean_) - cal_.g_mag) * clampf(dt_ / cfg_.up_tau_s, 0, 1);
            float k = clampf(dt_ / cfg_.up_tau_s, 0, 1);
            cal_.up = normalized(cal_.up + (g - cal_.up) * k);
            if (angleDeg(cal_.up, up_saved_) > 1.0f) {
                up_saved_ = cal_.up;
                dirty_ = true;
            }
        }
    } else {
        gref_age_ += dt_;
    }

    learnForward(f, riderBrake, lampDriven);
    updateCalState();

    if (tel_.cal != CalState::Ready || !cfg_.enabled) {
        tel_.state = LampState::Off;
        tel_.decel = tel_.decel_raw = 0;
        on_timer_ = off_timer_ = on_time_ = 0;
        hist_fill_ = 0;
        return;
    }

    // ---- longitudinal deceleration in the learned bike frame
    const Vec3 fwd = forwardAxis();
    tel_.decel_raw = -dot(f, fwd);

    // ---- bias: road grade + accelerometer offset
    // Frozen while the lamp is on, so a long engine-braking run does not fade
    // itself out. While off it is tracked:
    //  - quickly when the signal is steady and not accelerating (stopped, or
    //    constant speed on a grade);
    //  - slowly while the deviation is small (gradual grade changes) or after a
    //    rise was judged too slow to be engine braking (a grade, see below);
    //  - not at all during real acceleration/deceleration, which would otherwise
    //    be taken for a grade and cause a false trigger when it ends. A steady
    //    "acceleration" lasting longer than accel_hold_s is accepted as an uphill.
    if (tel_.state == LampState::Off) {
        const float dev = tel_.decel_raw - tel_.bias;
        neg_hold_ = (tel_.steady && dev <= -cfg_.off_mps2) ? neg_hold_ + dt_ : 0;
        float k = 0;
        if (tel_.steady && (dev > -cfg_.off_mps2 || neg_hold_ >= cfg_.accel_hold_s)) k = dt_ / cfg_.steady_tau_s;
        else if (std::fabs(dev) < cfg_.off_mps2 || rejected_latched_) k = dt_ / cfg_.slope_tau_s;
        tel_.bias += dev * clampf(k, 0, 1);
        tel_.bias = clampf(tel_.bias, -cfg_.bias_limit_mps2, cfg_.bias_limit_mps2);
    }
    tel_.decel = tel_.decel_raw - tel_.bias;
    const float d = tel_.decel;
    if (d < cfg_.off_mps2) rejected_latched_ = false;

    // decel history, for the onset-rate gate
    hist_[hist_pos_] = d;
    hist_pos_ = (hist_pos_ + 1) % hist_len_;
    if (hist_fill_ < hist_len_) hist_fill_++;

    // ---- lamp state machine
    if (tel_.state == LampState::Off) {
        const bool above = d >= cfg_.on_mps2 && tel_.excess < cfg_.corner_inhibit_mps2;
        on_timer_ = above ? on_timer_ + dt_ : 0;
        if (on_timer_ >= cfg_.on_confirm_s) {
            // Closing the throttle raises deceleration within a fraction of a
            // second; cresting a hill or rolling onto a downhill does so over
            // several seconds. Require a rise of at least (on - off) inside the
            // onset window.
            float lo = d;
            for (int i = 0; i < hist_fill_; i++) lo = hist_[i] < lo ? hist_[i] : lo;
            if (d - lo >= cfg_.on_mps2 - cfg_.off_mps2) {
                tel_.state = LampState::On;
                tel_.triggers++;
                on_time_ = off_timer_ = 0;
            } else if (!rejected_latched_) {
                tel_.rejected_slow++;   // slow rise: a grade, let the bias absorb it
                rejected_latched_ = true;
            }
        }
    } else {
        on_time_ += dt_;
        off_timer_ = d < cfg_.off_mps2 ? off_timer_ + dt_ : 0;
        if (off_timer_ >= cfg_.off_confirm_s && on_time_ >= cfg_.min_on_s) {
            tel_.state = LampState::Off;
            on_timer_ = 0;
        } else if (on_time_ >= cfg_.max_on_s) {
            // Too long to be engine braking from speed: treat as a grade change.
            tel_.state = LampState::Off;
            tel_.timeouts++;
            tel_.bias = clampf(tel_.decel_raw, -cfg_.bias_limit_mps2, cfg_.bias_limit_mps2);
            on_timer_ = 0;
            hist_fill_ = 0;
        }
    }
}

void BrakeDetector::learnForward(const Vec3& f, bool riderBrake, bool lampDriven) {
    const bool active = riderBrake && !lampDriven;
    if (!active) {
        if (in_event_) finishBrakeEvent();
        return;
    }
    if (!cal_.up_valid || gref_age_ > cfg_.gref_max_age_s) return;
    if (!in_event_) {
        in_event_ = true;
        ev_sum_ = Vec3();
        ev_abs_ = ev_time_ = 0;
    }
    // deviation from the pre-braking gravity reference, in the plane normal to "up"
    const Vec3 dh = reject(f - gref_, cal_.up);
    const float m = norm(dh);
    if (m >= cfg_.learn_min_mps2 && tel_.excess < cfg_.corner_inhibit_mps2) {
        ev_sum_ += dh * (-dt_);   // deceleration points backwards: forward = -dh
        ev_abs_ += m * dt_;
        ev_time_ += dt_;
    }
}

void BrakeDetector::finishBrakeEvent() {
    in_event_ = false;
    if (ev_time_ < 0.3f || ev_abs_ <= 0) return;
    const float consistency = norm(ev_sum_) / ev_abs_;
    if (consistency < 0.7f) return;   // braking mid-corner or on a rough road: skip
    cal_.brake_events++;
    if (cal_.fwd_manual) return;      // a manual axis is never overwritten

    if (cal_.fwd_valid) {
        const float ang = angleDeg(reject(ev_sum_, cal_.up), forwardAxis());
        if (ang > cfg_.relearn_angle_deg) {
            if (++disagree_ >= cfg_.relearn_events) {
                // The board has probably been remounted: start again from this event.
                cal_.fwd_sum = ev_sum_;
                cal_.fwd_abs = ev_abs_;
                cal_.fwd_time = ev_time_;
                cal_.fwd_valid = 0;
                disagree_ = 0;
                dirty_ = true;
            }
            return;
        }
    }
    disagree_ = 0;
    // merge, keeping a bounded memory so the estimate can still refine
    const float cap = 60.0f;
    if (cal_.fwd_abs > cap) {
        float s = cap / cal_.fwd_abs;
        cal_.fwd_sum *= s;
        cal_.fwd_abs *= s;
    }
    cal_.fwd_sum += ev_sum_;
    cal_.fwd_abs += ev_abs_;
    cal_.fwd_time += ev_time_;
    if (!cal_.fwd_valid && cal_.fwd_time >= cfg_.learn_required_s &&
        norm(cal_.fwd_sum) / cal_.fwd_abs >= cfg_.learn_consistency) {
        cal_.fwd_valid = 1;
    }
    dirty_ = true;
}

}  // namespace aegis
