#include "mma8451q.h"

volatile bool MMA8451Q::int_flag_ = false;

bool MMA8451Q::write(uint8_t reg, uint8_t val) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);
    wire_.write(val);
    if (wire_.endTransmission() != 0) {
        bus_errors_++;
        return false;
    }
    return true;
}

bool MMA8451Q::read(uint8_t reg, uint8_t* buf, size_t n) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);                                   // the MMA845xQ needs a repeated start for reads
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
    for (size_t i = 0; i < n; i++) buf[i] = wire_.read();   // register address auto-increments (F_READ = 0)
    return true;
}

bool MMA8451Q::init() {
    inits_++;
    uint8_t id = 0;
    if (!read(WHO_AM_I, &id, 1)) return false;
    who_ = id;
    if (id != kWhoAmIValue) return false;
    write(CTRL_REG2, 0x40);                             // RST: software reset (the device NAKs while it reboots)
    delay(2);
    for (int i = 0; i < 10 && !read(WHO_AM_I, &id, 1); i++) delay(1);
    bool ok = true;
    ok &= write(CTRL_REG1, 0x00);                       // standby: configuration registers are only writable here
    ok &= write(XYZ_DATA_CFG, static_cast<uint8_t>(range_));   // full scale, high-pass output off (we need gravity)
    ok &= write(CTRL_REG2, 0x02);                       // MODS = 10: high-resolution oversampling
    ok &= write(CTRL_REG3, 0x02);                       // IPOL = 1 (active high), push-pull
    ok &= write(F_SETUP, 0x00);                         // FIFO off before changing its mode
    ok &= write(F_SETUP, 0x40 | kFifoWatermark);        // F_MODE = 01 circular, watermark
    ok &= write(CTRL_REG4, 0x40);                       // INT_EN_FIFO
    ok &= write(CTRL_REG5, 0x40);                       // FIFO interrupt routed to INT1
    ok &= write(CTRL_REG1, static_cast<uint8_t>((odr_ << 3) | 0x01));   // DR, LNOISE = 0 (full 8 g range), ACTIVE
    if (!ok) return false;
    // 14-bit counts per g: 4096 / 2048 / 1024 for 2 / 4 / 8 g
    static const float counts_per_g[3] = {4096.0f, 2048.0f, 1024.0f};
    scale_ = 9.80665f / counts_per_g[range_];
    return true;
}

void MMA8451Q::push(const Sample& s) {
    int next = (head_ + 1) % kRing;
    if (next == tail_) {                                // full: drop the oldest
        tail_ = (tail_ + 1) % kRing;
        dropped_++;
    }
    ring_[head_] = s;
    head_ = next;
}

int MMA8451Q::readSamples(Sample* out, int maxSamples, uint32_t* dropped) {
    int n = 0;
    while (n < maxSamples && tail_ != head_) {
        out[n++] = ring_[tail_];
        tail_ = (tail_ + 1) % kRing;
    }
    if (dropped) *dropped = dropped_;
    dropped_ = 0;
    return n;
}

// Empties the sensor FIFO into the ring. Returns false on a bus error.
bool MMA8451Q::drain() {
    uint8_t st;
    if (!read(F_STATUS, &st, 1)) return false;          // with the FIFO on, STATUS is F_STATUS
    int count = st & 0x3F;                              // F_CNT
    if (count > kFifoDepth) count = kFifoDepth;
    if (st & 0x80) dropped_++;                          // F_OVF: circular mode overwrote the oldest samples
    for (int i = 0; i < count; i++) {
        uint8_t b[6];
        // with the FIFO on, a complete 0x01..0x06 read pops exactly one sample
        if (!read(OUT_X_MSB, b, sizeof b)) return false;
        // 14-bit, left-justified two's complement, MSB first
        int16_t x = static_cast<int16_t>((b[0] << 8) | b[1]) >> 2;
        int16_t y = static_cast<int16_t>((b[2] << 8) | b[3]) >> 2;
        int16_t z = static_cast<int16_t>((b[4] << 8) | b[5]) >> 2;
        push({x * scale_, y * scale_, z * scale_});
    }
    return true;                                        // the watermark interrupt clears once F_CNT drops below it
}

void MMA8451Q::onInt() { int_flag_ = true; }

void MMA8451Q::poll() {
    const uint32_t now = millis();
    if (!ok_ || reinit_) {
        if (!reinit_ && static_cast<int32_t>(now - retry_at_ms_) < 0) return;
        reinit_ = false;
        ok_ = init();
        failures_ = 0;
        last_drain_ms_ = now;
        if (!ok_) retry_at_ms_ = now + 1000;
        return;
    }
    // Drain on the watermark interrupt, or after ~1.5 watermark periods anyway: a missed edge
    // (INT1 stays high until the FIFO is drained) then costs a few ms, never samples.
    if (!int_flag_ && now - last_drain_ms_ < wait_ms_) return;
    int_flag_ = false;
    last_drain_ms_ = now;
    if (!drain()) {
        if (++failures_ >= 5) {
            ok_ = false;
            retry_at_ms_ = now;
        }
        return;
    }
    failures_ = 0;
}

void MMA8451Q::start(uint32_t intPin, Odr odr, Range range) {
    odr_ = odr;
    range_ = range;
    odr_hz_ = odr == ODR_400 ? 400.0f : odr == ODR_200 ? 200.0f : 100.0f;
    wait_ms_ = static_cast<uint32_t>(1.5f * kFifoWatermark * 1000.0f / odr_hz_) + 2;
    pinMode(intPin, INPUT_PULLDOWN);                    // defined level until init() makes INT1 push-pull
    attachInterrupt(intPin, onInt, RISING);
    retry_at_ms_ = millis();
    poll();
}
