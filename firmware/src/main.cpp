// AEGIS engine-braking brake-light controller, CH32X035 firmware (board rev 5).
//
// The board sits between the bike's switched +12 V, ground and the brake-lamp
// wire. When the rider brakes, the bike's own switch powers the lamp wire. When
// this firmware detects engine braking it drives the same wire through the
// VN7140AS high-side switch. See README.md.
//
// Safety rules enforced here, independent of the detector:
//   - the lamp output is driven low before anything else at boot;
//   - the lamp is only driven when the accelerometer is healthy, the supply is
//     within 8-16.5 V, and the high-side switch reports no fault;
//   - repeated output faults latch the output off until the next power cycle;
//   - the independent watchdog resets the chip (lamp off via the pull-down) if the loop stalls.
#include <Arduino.h>
#include <IWatchdog.h>
#include <Wire.h>
#include <stdarg.h>
#include "pins.h"
#include "brake_detector.h"
#include "mma8451q.h"
#include "settings.h"
#include "tinyfmt.h"

using aegis::BrakeDetector;
using aegis::CalState;
using aegis::Vec3;

namespace {

constexpr float VIN_MIN = 8.0f, VIN_MAX = 16.5f;     // allowed supply for driving the lamp
constexpr float BRK_HIGH_V = 6.0f, BRK_LOW_V = 3.0f;  // brake-wire thresholds (with hysteresis)
constexpr uint32_t SENSOR_TIMEOUT_MS = 100;
constexpr uint32_t CAL_SAVE_INTERVAL_MS = 60000;
constexpr uint32_t FAULT_RETRY_MS = 10000;
constexpr int FAULT_LATCH_COUNT = 3;
constexpr uint32_t WDT_TIMEOUT_MS = 2000;

constexpr float VIN_USB_ONLY = 6.0f;                  // below this the board runs from USB only
constexpr MMA8451Q::Odr ACC_ODR = MMA8451Q::ODR_200;
constexpr int ACC_HZ = 200;                          // must match ACC_ODR; the detector decimates to 50 Hz

MMA8451Q acc(Wire, board::ACC_ADDR);
BrakeDetector det;

// ---- sensor health
uint32_t last_sample_ms = 0, last_reinit_ms = 0;
uint32_t samples_total = 0, samples_dropped = 0;
Vec3 last_raw;
uint32_t stuck_count = 0;
Vec3 mag_acc;
int mag_n = 0;
bool acc_plausible = true;

// ---- analog inputs (filtered, volts at the wire)
float vin_v = 0, brk_v = 0, isns_mv = 0;
bool brake_wire_high = false;

// ---- lamp output
bool lamp_on = false;
uint32_t lamp_change_ms = 0;
uint32_t test_until_ms = 0;
int fault_count = 0;
bool fault_latched = false;
uint32_t fault_until_ms = 0;
uint32_t sense_bad_since = 0, wire_bad_since = 0;   // 0 = condition not present
const char* last_fault = "none";

// ---- telemetry
uint32_t det_us_total = 0, det_us_max = 0, det_calls = 0;   // detector cost per sample (soft float on RV32)
uint32_t loop_us_max = 0;
bool streaming = false;
uint32_t last_stream_ms = 0, last_cal_save_ms = 0;

// Console output: printf-style, through tinyfmt (newlib-nano's printf has no float support here).
void cprintf(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
void cprintf(const char* fmt, ...) {
    char buf[192];
    va_list ap;
    va_start(ap, fmt);
    int n = tinyfmt::vformat(buf, sizeof buf, fmt, ap);
    va_end(ap);
    Serial.write(reinterpret_cast<const uint8_t*>(buf), n < static_cast<int>(sizeof buf) ? n : sizeof buf - 1);
}

float readMilliVolts(uint32_t pin) { return analogRead(pin) * (board::ADC_REF_MV / board::ADC_FULL); }
float readVolts(uint32_t pin) { return readMilliVolts(pin) * 0.001f; }

void reboot() {
    delay(50);
    NVIC_SystemReset();
}

void setLamp(bool on) {
    if (on == lamp_on) return;
    lamp_on = on;
    lamp_change_ms = millis();
    sense_bad_since = wire_bad_since = 0;
    digitalWrite(board::PIN_LAMP_EN, on ? HIGH : LOW);
}

// Feed every queued sample to the detector and keep basic plausibility checks.
// The accelerometer driver (lib/mma8451q) owns the I2C bus and re-initialises the sensor itself.
void serviceAccelerometer() {
    const uint32_t now = millis();
    MMA8451Q::Sample buf[32];
    uint32_t dropped = 0;
    const int n = acc.readSamples(buf, 32, &dropped);
    samples_dropped += dropped;
    if (n == 0) {
        if (now - last_sample_ms > SENSOR_TIMEOUT_MS && now - last_reinit_ms > 1000) {
            last_reinit_ms = now;
            stuck_count = 0;
            acc.requestReinit();
            cprintf("[acc] no data (sensor %s, WHO_AM_I 0x%02X), re-initialising\n", acc.ok() ? "up" : "down",
                          acc.whoAmI());
        }
        return;
    }
    last_sample_ms = now;
    // The brake wire is ours while we drive it, and needs a moment to fall after we release it.
    const bool rider_brake = brake_wire_high && !lamp_on && (now - lamp_change_ms > 100);
    for (int i = 0; i < n; i++) {
        Vec3 a(buf[i].x, buf[i].y, buf[i].z);
        // stuck-output check: a live MEMS sensor always shows some noise
        if (a.x == last_raw.x && a.y == last_raw.y && a.z == last_raw.z) stuck_count++;
        else stuck_count = 0;
        last_raw = a;
        mag_acc += a;
        if (++mag_n >= ACC_HZ) {   // 1 s mean must look like gravity plus motion
            float m = aegis::norm(mag_acc / static_cast<float>(mag_n));
            acc_plausible = m > 3.0f && m < 25.0f;
            mag_acc = Vec3();
            mag_n = 0;
        }
        const uint32_t t0 = micros();
        det.addSample(a, rider_brake, lamp_on);
        const uint32_t dt = micros() - t0;
        det_us_total += dt;
        det_calls++;
        if (dt > det_us_max) det_us_max = dt;
        samples_total++;
    }
}

void serviceAnalog() {
    static uint32_t last = 0;
    const uint32_t now = millis();
    if (now - last < 5) return;
    last = now;
    const float k = 0.3f;   // ~15 ms smoothing at 200 Hz
    vin_v += (readVolts(board::PIN_VIN_SNS) * board::DIVIDER - vin_v) * k;
    brk_v += (readVolts(board::PIN_BRK_SNS) * board::DIVIDER - brk_v) * k;
    isns_mv += (readMilliVolts(board::PIN_LAMP_ISNS) - isns_mv) * k;
    if (brake_wire_high && brk_v < BRK_LOW_V) brake_wire_high = false;
    else if (!brake_wire_high && brk_v > BRK_HIGH_V) brake_wire_high = true;
}

float lampCurrentA() { return isns_mv * 0.001f / board::SENSE_R * board::SENSE_K; }

void recordFault(const char* why) {
    last_fault = why;
    fault_count++;
    fault_until_ms = millis() + FAULT_RETRY_MS;
    if (fault_count >= FAULT_LATCH_COUNT) fault_latched = true;
    cprintf("[lamp] FAULT: %s (%d%s)\n", why, fault_count, fault_latched ? ", output latched off" : "");
}

void serviceLamp() {
    const uint32_t now = millis();
    const bool sensor_ok = acc.ok() && acc_plausible && stuck_count < ACC_HZ && now - last_sample_ms < SENSOR_TIMEOUT_MS;
    const bool supply_ok = vin_v >= VIN_MIN && vin_v <= VIN_MAX;
    const bool fault_ok = !fault_latched && static_cast<int32_t>(now - fault_until_ms) >= 0;
    const bool testing = test_until_ms && static_cast<int32_t>(test_until_ms - now) > 0;
    if (!testing) test_until_ms = 0;
    const bool want = (det.lampRequest() && sensor_ok) || testing;
    setLamp(want && supply_ok && fault_ok);

    // Output diagnostics while driving, after a settling time.
    if (lamp_on && now - lamp_change_ms > 30) {
        auto track = [now](bool bad, uint32_t& since) {
            if (!bad) since = 0;
            else if (!since) since = now ? now : 1;
            return since ? now - since : 0u;
        };
        // MultiSense at its high clamp: overload, short, or thermal shutdown.
        const uint32_t sense_bad = track(isns_mv > board::SENSE_FAULT_MV, sense_bad_since);
        // Our output did not pull the wire up: shorted lamp wire or dead switch.
        const uint32_t wire_bad = track(brk_v < BRK_HIGH_V, wire_bad_since);
        if (sense_bad > 20) {
            setLamp(false);
            recordFault("high-side switch overload / thermal");
        } else if (wire_bad > 50) {
            setLamp(false);
            recordFault("lamp wire did not rise (short?)");
        }
    }
}

void printStatus() {
    const auto& t = det.telemetry();
    const auto& c = det.calibration();
    const auto& cfg = det.config();
    const Vec3 u = det.upAxis(), f = det.forwardAxis();
    static const char* cal_names[] = {"waiting for gravity (hold still)", "learning forward (brake normally a few times)",
                                      "ready"};
    cprintf("AEGIS  uptime %lus  samples %lu  dropped %lu  i2c errors %lu  sensor inits %lu\n", millis() / 1000,
                  (unsigned long)samples_total, (unsigned long)samples_dropped, (unsigned long)acc.busErrors(),
                  (unsigned long)acc.inits());
    cprintf("  calibration: %s  (learn %.0f%%, %lu rider brake events)\n", cal_names[(int)t.cal],
                  t.learn_progress * 100, (unsigned long)c.brake_events);
    cprintf("  up  (sensor) = %+.3f %+.3f %+.3f\n", u.x, u.y, u.z);
    cprintf("  fwd (sensor) = %+.3f %+.3f %+.3f %s\n", f.x, f.y, f.z, c.fwd_manual ? "(manual)" : "");
    cprintf("  decel %.2f m/s^2 (raw %.2f, grade/offset bias %.2f)  lamp %s%s\n", t.decel, t.decel_raw, t.bias,
                  lamp_on ? "ON" : "off", cfg.enabled ? "" : "  [detector DISABLED]");
    cprintf("  thresholds on %.2f / off %.2f m/s^2, triggers %lu, timeouts %lu, slow-rise rejects %lu, remounts %lu\n",
                  cfg.on_mps2, cfg.off_mps2, (unsigned long)t.triggers, (unsigned long)t.timeouts,
                  (unsigned long)t.rejected_slow, (unsigned long)t.remounts);
    cprintf("  VIN %.2f V  brake wire %.2f V (%s)  lamp current ~%.2f A  power from %s\n", vin_v, brk_v,
                  brake_wire_high ? "high" : "low", lampCurrentA(), vin_v < VIN_USB_ONLY ? "USB only" : "12 V");
    cprintf("  cpu: detector %lu us/sample avg, %lu max; longest loop pass %lu us\n",
            (unsigned long)(det_calls ? det_us_total / det_calls : 0), (unsigned long)det_us_max, (unsigned long)loop_us_max);
    det_us_total = det_calls = det_us_max = loop_us_max = 0;
    cprintf("  sensor %s  faults %d%s  last fault: %s\n", acc.ok() && acc_plausible ? "ok" : "FAULT", fault_count,
                  fault_latched ? " (LATCHED)" : "", last_fault);
}

void printHelp() {
    Serial.println(
        "Commands:\n"
        "  status              show state and calibration\n"
        "  stream on|off       10 Hz CSV: ms,fx,fy,fz,decel,bias,lamp,cal,brk_v,vin_v,lamp_a\n"
        "  cal reset           forget the mounting calibration and learn again\n"
        "  fwd <axis>          set forward by hand: +x -x +y -y +z -z (sensor axes)\n"
        "  set on <m/s2>       activation threshold   (default 1.3)\n"
        "  set off <m/s2>      release threshold      (default 0.7)\n"
        "  set maxon <s>       longest lamp pulse     (default 15)\n"
        "  enable | disable    turn engine-brake detection on/off (persists)\n"
        "  test <s>            drive the lamp for up to 5 s (needs 12 V)\n"
        "  clearfault          clear a latched output fault\n"
        "  defaults            restore default thresholds\n"
        "  factory             erase all settings and calibration, then reboot\n"
        "  bootloader          restart into the ROM USB bootloader (for pio run -t upload)\n"
        "  reboot");
}

void handleCommand(String line) {
    line.trim();
    if (line.length() == 0) return;
    String cmd = line, arg;
    int sp = line.indexOf(' ');
    if (sp > 0) {
        cmd = line.substring(0, sp);
        arg = line.substring(sp + 1);
        arg.trim();
    }
    cmd.toLowerCase();
    arg.toLowerCase();
    aegis::DetectorConfig cfg = det.config();
    if (cmd == "help" || cmd == "?") printHelp();
    else if (cmd == "status") printStatus();
    else if (cmd == "stream") streaming = arg != "off";
    else if (cmd == "cal" && arg == "reset") {
        det.clearCalibration();
        settings::saveCalibration(det.calibration());
        det.clearDirty();
        Serial.println("calibration cleared: hold still, then brake normally a few times");
    } else if (cmd == "fwd") {
        Vec3 v;
        if (arg == "+x") v = Vec3(1, 0, 0);
        else if (arg == "-x") v = Vec3(-1, 0, 0);
        else if (arg == "+y") v = Vec3(0, 1, 0);
        else if (arg == "-y") v = Vec3(0, -1, 0);
        else if (arg == "+z") v = Vec3(0, 0, 1);
        else if (arg == "-z") v = Vec3(0, 0, -1);
        else {
            Serial.println("usage: fwd +x|-x|+y|-y|+z|-z");
            return;
        }
        if (aegis::angleDeg(v, det.upAxis()) < 30 || aegis::angleDeg(v, det.upAxis()) > 150) {
            Serial.println("that axis is (nearly) vertical for this mounting; refusing");
            return;
        }
        det.setManualForward(v);
        settings::saveCalibration(det.calibration());
        det.clearDirty();
        Serial.println("forward axis set");
    } else if (cmd == "set") {
        int sp2 = arg.indexOf(' ');
        String key = sp2 > 0 ? arg.substring(0, sp2) : arg;
        float val = sp2 > 0 ? tinyfmt::parseFloat(arg.c_str() + sp2 + 1) : NAN;
        if (key == "on" && val >= 0.8f && val <= 5.0f && val > cfg.off_mps2) cfg.on_mps2 = val;
        else if (key == "off" && val >= 0.3f && val < cfg.on_mps2) cfg.off_mps2 = val;
        else if (key == "maxon" && val >= 3.0f && val <= 60.0f) cfg.max_on_s = val;
        else {
            Serial.println("usage: set on <0.8..5, > off> | set off <0.3.., < on> | set maxon <3..60>");
            return;
        }
        det.setConfig(cfg);
        settings::saveConfig(cfg);
        Serial.println("saved");
    } else if (cmd == "enable" || cmd == "disable") {
        cfg.enabled = cmd == "enable";
        det.setConfig(cfg);
        settings::saveConfig(cfg);
        cprintf("engine-brake detection %s\n", cfg.enabled ? "enabled" : "disabled");
    } else if (cmd == "test") {
        float s = tinyfmt::parseFloat(arg.c_str());
        if (s <= 0 || s > 5) s = 1;
        test_until_ms = millis() + static_cast<uint32_t>(s * 1000);
        cprintf("lamp test %.1f s (VIN %.1f V)\n", s, vin_v);
    } else if (cmd == "clearfault") {
        fault_latched = false;
        fault_count = 0;
        fault_until_ms = millis();
        last_fault = "none";
        Serial.println("faults cleared");
    } else if (cmd == "defaults") {
        aegis::DetectorConfig d;
        det.setConfig(d);
        settings::saveConfig(d);
        Serial.println("defaults restored");
    } else if (cmd == "factory") {
        setLamp(false);
        settings::eraseAll();
        Serial.println("erased; rebooting");
        reboot();
    } else if (cmd == "reboot") {
        setLamp(false);
        reboot();
    } else if (cmd == "bootloader") {
        setLamp(false);
        Serial.println("starting the USB bootloader; flash with pio run -t upload");
        delay(50);
        SystemReset_StartMode(Start_Mode_BOOT);   // the next reset starts the ROM bootloader instead of this firmware
        NVIC_SystemReset();
    } else Serial.println("unknown command; type help");
}

void serviceConsole() {
    static String line;
    while (Serial.available()) {
        char c = static_cast<char>(Serial.read());
        if (c == '\r' || c == '\n') {
            handleCommand(line);
            line = "";
        } else if (line.length() < 80) {
            line += c;
        }
    }
    const uint32_t now = millis();
    if (streaming && now - last_stream_ms >= 100) {
        last_stream_ms = now;
        const auto& t = det.telemetry();
        cprintf("%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.2f,%.2f,%.2f\n", (unsigned long)now, t.f.x, t.f.y, t.f.z,
                      t.decel, t.bias, lamp_on ? 1 : 0, (int)t.cal, brk_v, vin_v, lampCurrentA());
    }
}

void serviceCalibrationSave() {
    const uint32_t now = millis();
    if (!det.calibrationDirty() || lamp_on) return;
    // save the first calibration milestones promptly, then rate-limit to protect the flash
    const bool milestone = det.telemetry().cal != CalState::NeedUp && last_cal_save_ms == 0;
    if (!milestone && now - last_cal_save_ms < CAL_SAVE_INTERVAL_MS) return;
    if (settings::saveCalibration(det.calibration())) {
        det.clearDirty();
        last_cal_save_ms = now ? now : 1;
    }
}

void setupWatchdog() { IWatchdog.begin(WDT_TIMEOUT_MS * 1000); }   // timeout in us

}  // namespace

void setup() {
    // Lamp off before anything else (R27 also pulls it down during reset).
    pinMode(board::PIN_LAMP_EN, OUTPUT);
    digitalWrite(board::PIN_LAMP_EN, LOW);
    pinMode(board::PIN_HSS_SEN, OUTPUT);
    digitalWrite(board::PIN_HSS_SEN, HIGH);   // MultiSense on: current/fault feedback

    analogReadResolution(12);
    settings::begin();

    Serial.begin(115200);
    const uint32_t t0 = millis();
    while (!Serial && millis() - t0 < 300) delay(10);   // don't wait long for USB: the bike has no host

    aegis::DetectorConfig cfg;
    const bool have_cfg = settings::loadConfig(cfg);
    cfg.sample_hz = ACC_HZ;   // fixed by the sensor setup, never taken from stored settings
    det.setConfig(cfg);
    aegis::Calibration cal;
    const bool have_cal = settings::loadCalibration(cal);
    if (have_cal) det.setCalibration(cal);
    cprintf("\nAEGIS engine-brake light  (settings %s, calibration %s)\n", have_cfg ? "loaded" : "default",
                  have_cal ? "loaded" : "none");

    Wire.setSDA(board::PIN_SDA);
    Wire.setSCL(board::PIN_SCL);
    Wire.begin();
    Wire.setClock(400000);
    acc.start(board::PIN_ACC_INT1, ACC_ODR, MMA8451Q::FS_8G);
    last_sample_ms = last_reinit_ms = millis();

    // prime the analog filters
    vin_v = readVolts(board::PIN_VIN_SNS) * board::DIVIDER;
    brk_v = readVolts(board::PIN_BRK_SNS) * board::DIVIDER;
    isns_mv = readMilliVolts(board::PIN_LAMP_ISNS);

    setupWatchdog();
    Serial.println("type 'help' for commands");
}

void loop() {
    static uint32_t last_us = micros();
    const uint32_t now_us = micros();
    if (now_us - last_us > loop_us_max) loop_us_max = now_us - last_us;
    last_us = now_us;
    IWatchdog.reload();
    acc.poll();
    serviceAnalog();
    serviceAccelerometer();
    serviceLamp();
    serviceConsole();
    serviceCalibrationSave();
    delay(1);
}
