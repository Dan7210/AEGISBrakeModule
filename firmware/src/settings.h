// Persistent settings and calibration (NVS via Preferences).
#pragma once
#include <Preferences.h>
#include "brake_detector.h"

namespace settings {

struct StoredConfig {
    static constexpr uint32_t kMagic = 0xAE61C0F1u;
    uint32_t magic = kMagic;
    uint32_t size = sizeof(aegis::DetectorConfig);
    aegis::DetectorConfig cfg;
};

inline bool loadConfig(aegis::DetectorConfig& out) {
    Preferences p;
    if (!p.begin("aegis", true)) return false;
    StoredConfig s;
    bool ok = p.getBytesLength("cfg") == sizeof(s) && p.getBytes("cfg", &s, sizeof(s)) == sizeof(s) &&
              s.magic == StoredConfig::kMagic && s.size == sizeof(aegis::DetectorConfig);
    p.end();
    if (ok) out = s.cfg;
    return ok;
}

inline bool saveConfig(const aegis::DetectorConfig& cfg) {
    Preferences p;
    if (!p.begin("aegis", false)) return false;
    StoredConfig s;
    s.cfg = cfg;
    bool ok = p.putBytes("cfg", &s, sizeof(s)) == sizeof(s);
    p.end();
    return ok;
}

inline bool loadCalibration(aegis::Calibration& out) {
    Preferences p;
    if (!p.begin("aegis", true)) return false;
    aegis::Calibration c;
    bool ok = p.getBytesLength("cal") == sizeof(c) && p.getBytes("cal", &c, sizeof(c)) == sizeof(c) &&
              c.magic == aegis::Calibration::kMagic && c.version == aegis::Calibration::kVersion;
    p.end();
    if (ok) out = c;
    return ok;
}

inline bool saveCalibration(const aegis::Calibration& c) {
    Preferences p;
    if (!p.begin("aegis", false)) return false;
    bool ok = p.putBytes("cal", &c, sizeof(c)) == sizeof(c);
    p.end();
    return ok;
}

inline void eraseAll() {
    Preferences p;
    if (p.begin("aegis", false)) {
        p.clear();
        p.end();
    }
}

}  // namespace settings
