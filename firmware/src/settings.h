// Persistent settings and calibration, in the EEPROM emulation of the CH32X035 core
// (the last 1 KB of flash; EEPROM.commit() erases and rewrites it).
#pragma once
#include <EEPROM.h>
#include "brake_detector.h"

namespace settings {

struct StoredConfig {
    static constexpr uint32_t kMagic = 0xAE61C0F1u;
    uint32_t magic = kMagic;
    uint32_t size = sizeof(aegis::DetectorConfig);
    aegis::DetectorConfig cfg;
};

constexpr int kCfgAddr = 0;
constexpr int kCalAddr = 256;
static_assert(sizeof(StoredConfig) <= kCalAddr, "config record overlaps the calibration record");
static_assert(kCalAddr + sizeof(aegis::Calibration) <= 1024, "calibration does not fit the 1 KB EEPROM page");

inline void begin() { EEPROM.begin(); }

inline bool loadConfig(aegis::DetectorConfig& out) {
    StoredConfig s;
    EEPROM.get(kCfgAddr, s);
    if (s.magic != StoredConfig::kMagic || s.size != sizeof(aegis::DetectorConfig)) return false;
    out = s.cfg;
    return true;
}

inline bool saveConfig(const aegis::DetectorConfig& cfg) {
    StoredConfig s;
    s.cfg = cfg;
    EEPROM.put(kCfgAddr, s);
    return EEPROM.commit();
}

inline bool loadCalibration(aegis::Calibration& out) {
    aegis::Calibration c;
    EEPROM.get(kCalAddr, c);
    if (c.magic != aegis::Calibration::kMagic || c.version != aegis::Calibration::kVersion) return false;
    out = c;
    return true;
}

inline bool saveCalibration(const aegis::Calibration& c) {
    EEPROM.put(kCalAddr, c);
    return EEPROM.commit();
}

inline void eraseAll() {
    for (size_t i = 0; i < EEPROM.length(); i++) EEPROM.write(static_cast<int>(i), 0xFF);
    EEPROM.commit();
}

}  // namespace settings
