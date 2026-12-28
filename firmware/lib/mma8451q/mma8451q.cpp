#include "mma8451q.h"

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

int MMA8451Q::readSamples(Sample* out, int maxSamples, uint32_t* dropped) {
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

// Empties the sensor FIFO into the ring. Returns false on a bus error.
bool MMA8451Q::drain() {
    uint8_t st;
    if (!read(F_STATUS, &st, 1)) return false;          // with the FIFO on, STATUS is F_STATUS
    int count = st & 0x3F;                              // F_CNT
    if (count > kFifoDepth) count = kFifoDepth;
    if (st & 0x80) {                                    // F_OVF: circular mode overwrote the oldest samples
        portENTER_CRITICAL(&mux_);
        dropped_++;
        portEXIT_CRITICAL(&mux_);
    }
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

void IRAM_ATTR MMA8451Q::onInt(void* self) {
    BaseType_t woken = pdFALSE;
    vTaskNotifyGiveFromISR(static_cast<MMA8451Q*>(self)->task_, &woken);
    if (woken) portYIELD_FROM_ISR();
}

void MMA8451Q::taskEntry(void* self) { static_cast<MMA8451Q*>(self)->run(); }

void MMA8451Q::run() {
    // Wake on the watermark interrupt, or after ~1.5 watermark periods anyway: a missed edge
    // (INT1 stays high until the FIFO is drained) then costs a few ms, never samples.
    const TickType_t wait = pdMS_TO_TICKS(static_cast<uint32_t>(1.5f * kFifoWatermark * 1000.0f / odr_hz_) + 2);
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
        ulTaskNotifyTake(pdTRUE, wait);
        if (!drain()) {
            if (++failures >= 5) ok_ = false;
            continue;
        }
        failures = 0;
    }
}

bool MMA8451Q::start(int intPin, Odr odr, Range range, UBaseType_t priority) {
    int_pin_ = intPin;
    odr_ = odr;
    range_ = range;
    odr_hz_ = odr == ODR_400 ? 400.0f : odr == ODR_200 ? 200.0f : 100.0f;
    if (xTaskCreate(taskEntry, "mma8451q", 3072, this, priority, &task_) != pdPASS) return false;
    pinMode(int_pin_, INPUT_PULLDOWN);                  // defined level until init() makes INT1 push-pull
    attachInterruptArg(digitalPinToInterrupt(int_pin_), onInt, this, RISING);
    return true;
}
