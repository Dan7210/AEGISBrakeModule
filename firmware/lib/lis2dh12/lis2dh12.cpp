#include "lis2dh12.h"

bool LIS2DH12::write(uint8_t reg, uint8_t val) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);
    wire_.write(val);
    if (wire_.endTransmission() != 0) {
        bus_errors_++;
        return false;
    }
    return true;
}

bool LIS2DH12::read(uint8_t reg, uint8_t* buf, size_t n) {
    wire_.beginTransmission(addr_);
    wire_.write(n > 1 ? (reg | 0x80) : reg);   // MSb of the sub-address = auto-increment
    if (wire_.endTransmission(false) != 0) {
        bus_errors_++;
        return false;
    }
    size_t got = wire_.requestFrom(addr_, static_cast<uint8_t>(n));
    if (got != n) {
        bus_errors_++;
        while (wire_.available()) wire_.read();
        return false;
    }
    for (size_t i = 0; i < n; i++) buf[i] = wire_.read();
    return true;
}

uint8_t LIS2DH12::whoAmI() {
    uint8_t v = 0;
    return read(WHO_AM_I, &v, 1) ? v : 0;
}

bool LIS2DH12::begin(Odr odr, Range range, uint8_t watermark) {
    if (whoAmI() != kWhoAmIValue) return false;
    // reboot memory content, then wait for it to finish
    write(CTRL_REG5, 0x80);
    delay(10);
    bool ok = true;
    ok &= write(CTRL_REG1, 0x00);                       // power down while configuring
    ok &= write(FIFO_CTRL, 0x00);                       // bypass mode clears the FIFO
    ok &= write(CTRL_REG2, 0x00);                       // high-pass filter off: we need gravity
    ok &= write(CTRL_REG3, 0x04);                       // I1_WTM: FIFO watermark on INT1
    // BDU=1, FS, HR=1 (12-bit; bandwidth ODR/9 acts as the anti-alias filter)
    ok &= write(CTRL_REG4, 0x80 | (static_cast<uint8_t>(range) << 4) | 0x08);
    ok &= write(CTRL_REG5, 0x40);                       // FIFO_EN
    ok &= write(CTRL_REG6, 0x00);                       // INT active high
    if (watermark > 31) watermark = 31;
    ok &= write(FIFO_CTRL, 0x80 | watermark);           // stream mode, FTH
    ok &= write(CTRL_REG1, (static_cast<uint8_t>(odr) << 4) | 0x07);   // ODR, LPen=0, XYZ on
    if (!ok) return false;

    // mg per digit in high-resolution mode: 1, 2, 4, 12 for 2/4/8/16 g
    static const float mg_per_digit[4] = {1.0f, 2.0f, 4.0f, 12.0f};
    scale_ = mg_per_digit[range] * 0.001f * 9.80665f;
    odr_hz_ = odr == ODR_100 ? 100.0f : odr == ODR_200 ? 200.0f : 400.0f;
    delay(20);   // turn-on time in HR mode is 7/ODR
    return true;
}

int LIS2DH12::readFifo(Sample* out, int maxSamples, bool* overrun) {
    uint8_t src = 0;
    if (!read(FIFO_SRC, &src, 1)) return -1;
    if (overrun) *overrun = (src & 0x40) != 0;
    int n = src & 0x1F;
    if (src & 0x40) n = 32;   // OVRN_FIFO: the FIFO holds 32 unread samples (FSS cannot count to 32)
    if (n > maxSamples) n = maxSamples;
    int done = 0;
    // The Arduino-ESP32 Wire buffer is 128 bytes: read at most 16 samples per transfer.
    while (done < n) {
        int chunk = n - done;
        if (chunk > 16) chunk = 16;
        uint8_t buf[16 * 6];
        if (!read(OUT_X_L, buf, chunk * 6)) return done > 0 ? done : -1;
        for (int i = 0; i < chunk; i++) {
            const uint8_t* p = buf + i * 6;
            // 12-bit, left-justified two's complement
            int16_t x = static_cast<int16_t>(p[0] | (p[1] << 8)) >> 4;
            int16_t y = static_cast<int16_t>(p[2] | (p[3] << 8)) >> 4;
            int16_t z = static_cast<int16_t>(p[4] | (p[5] << 8)) >> 4;
            out[done + i] = {x * scale_, y * scale_, z * scale_};
        }
        done += chunk;
    }
    return done;
}
