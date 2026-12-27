// Minimal LIS2DH12 driver: high-resolution mode, FIFO in stream mode,
// watermark interrupt on INT1. Register values from the ST datasheet (DocID025056).
#pragma once
#include <Arduino.h>
#include <Wire.h>

class LIS2DH12 {
public:
    enum Odr : uint8_t { ODR_100 = 0x5, ODR_200 = 0x6, ODR_400 = 0x7 };
    enum Range : uint8_t { FS_2G = 0, FS_4G = 1, FS_8G = 2, FS_16G = 3 };

    struct Sample { float x, y, z; };   // m/s^2, sensor axes

    explicit LIS2DH12(TwoWire& wire = Wire, uint8_t addr = 0x18) : wire_(wire), addr_(addr) {}

    // Returns false if WHO_AM_I does not match or any write fails.
    bool begin(Odr odr = ODR_400, Range range = FS_8G, uint8_t watermark = 16);
    // Reads up to maxSamples samples from the FIFO. Returns the count read, or -1 on a bus error.
    int readFifo(Sample* out, int maxSamples, bool* overrun = nullptr);
    uint8_t whoAmI();
    float odrHz() const { return odr_hz_; }
    uint32_t busErrors() const { return bus_errors_; }

    static constexpr uint8_t kWhoAmIValue = 0x33;

private:
    bool write(uint8_t reg, uint8_t val);
    bool read(uint8_t reg, uint8_t* buf, size_t n);

    TwoWire& wire_;
    uint8_t addr_;
    float scale_ = 0;      // m/s^2 per 12-bit count
    float odr_hz_ = 400;
    uint32_t bus_errors_ = 0;

    // registers
    static constexpr uint8_t WHO_AM_I = 0x0F, CTRL_REG1 = 0x20, CTRL_REG2 = 0x21, CTRL_REG3 = 0x22,
                             CTRL_REG4 = 0x23, CTRL_REG5 = 0x24, CTRL_REG6 = 0x25, OUT_X_L = 0x28,
                             FIFO_CTRL = 0x2E, FIFO_SRC = 0x2F;
};
