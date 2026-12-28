#include "mma8452q.h"

bool MMA8452Q::write(uint8_t reg, uint8_t val) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);
    wire_.write(val);
    if (wire_.endTransmission() != 0) {
        bus_errors_++;
        return false;
    }
    return true;
}

bool MMA8452Q::read(uint8_t reg, uint8_t* buf, size_t n) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);                                   // the MMA8452Q needs a repeated start for reads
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

bool MMA8452Q::init() {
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
    ok &= write(CTRL_REG2, 0x02);                       // MODS = 10: high-resolution oversampling (OS ratio 8 at 200 Hz)
    ok &= write(CTRL_REG3, 0x02);                       // IPOL = 1 (active high), push-pull
    ok &= write(CTRL_REG4, 0x01);                       // INT_EN_DRDY
    ok &= write(CTRL_REG5, 0x01);                       // data ready routed to INT1
    ok &= write(CTRL_REG1, static_cast<uint8_t>((odr_ << 3) | 0x01));   // DR, LNOISE = 0 (full 8 g range), ACTIVE
    if (!ok) return false;
    // 12-bit counts per g: 1024 / 512 / 256 for 2 / 4 / 8 g
    static const float counts_per_g[3] = {1024.0f, 512.0f, 256.0f};
    scale_ = 9.80665f / counts_per_g[range_];
    // the first samples after power-up are not precise: discard three
    delay(static_cast<uint32_t>(3 * 1000.0f / odr_hz_) + 1);
    uint8_t buf[7];
    read(STATUS, buf, sizeof buf);
    return true;
}

void MMA8452Q::push(const Sample& s) {
    portENTER_CRITICAL(&mux_);
    int next = (head_ + 1) % kRing;
    if (next == tail_) {                                // full: drop the oldest
        tail_ = (tail_ + 1) % kRing;
        dropped_++;
    }
    ring_[head_] = s;
    head_ = next;
    portEXIT_CRITICAL(&mux_);
}

int MMA8452Q::readSamples(Sample* out, int maxSamples, uint32_t* dropped) {
    int n = 0;
    portENTER_CRITICAL(&mux_);
    while (n < maxSamples && tail_ != head_) {
        out[n++] = ring_[tail_];
        tail_ = (tail_ + 1) % kRing;
    }
    if (dropped) *dropped = dropped_;
    dropped_ = 0;
    portEXIT_CRITICAL(&mux_);
    return n;
}

void IRAM_ATTR MMA8452Q::onInt(void* self) {
    BaseType_t woken = pdFALSE;
    vTaskNotifyGiveFromISR(static_cast<MMA8452Q*>(self)->task_, &woken);
    if (woken) portYIELD_FROM_ISR();
}

void MMA8452Q::taskEntry(void* self) { static_cast<MMA8452Q*>(self)->run(); }

void MMA8452Q::run() {
    const TickType_t wait = pdMS_TO_TICKS(static_cast<uint32_t>(2 * 1000.0f / odr_hz_) + 2);
    int failures = 0;
    for (;;) {
        if (!ok_ || reinit_) {
            reinit_ = false;
            ok_ = init();
            failures = 0;
            if (!ok_) {
                vTaskDelay(pdMS_TO_TICKS(1000));
                continue;
            }
        }
        // Wait for data ready. The timeout also covers a missed edge: INT1 stays high until the
        // data are read, so no new edge would come; the STATUS read below clears it.
        ulTaskNotifyTake(pdTRUE, wait);
        uint8_t b[7];
        if (!read(STATUS, b, sizeof b)) {
            if (++failures >= 5) ok_ = false;
            continue;
        }
        failures = 0;
        if (!(b[0] & 0x08)) continue;                   // ZYXDR: no new sample
        if (b[0] & 0x80) {                              // ZYXOW: a sample was overwritten before we read it
            portENTER_CRITICAL(&mux_);
            dropped_++;
            portEXIT_CRITICAL(&mux_);
        }
        // 12-bit, left-justified two's complement, MSB first
        int16_t x = static_cast<int16_t>((b[1] << 8) | b[2]) >> 4;
        int16_t y = static_cast<int16_t>((b[3] << 8) | b[4]) >> 4;
        int16_t z = static_cast<int16_t>((b[5] << 8) | b[6]) >> 4;
        push({x * scale_, y * scale_, z * scale_});
    }
}

bool MMA8452Q::start(int intPin, Odr odr, Range range, UBaseType_t priority) {
    int_pin_ = intPin;
    odr_ = odr;
    range_ = range;
    odr_hz_ = odr == ODR_400 ? 400.0f : odr == ODR_200 ? 200.0f : 100.0f;
    if (xTaskCreate(taskEntry, "mma8452q", 3072, this, priority, &task_) != pdPASS) return false;
    pinMode(int_pin_, INPUT);
    attachInterruptArg(digitalPinToInterrupt(int_pin_), onInt, this, RISING);
    return true;
}
