#include "mc3479.h"

bool MC3479::write(uint8_t reg, uint8_t val) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);
    wire_.write(val);
    if (wire_.endTransmission() != 0) {
        bus_errors_++;
        return false;
    }
    return true;
}

bool MC3479::read(uint8_t reg, uint8_t* buf, size_t n) {
    wire_.beginTransmission(addr_);
    wire_.write(reg);
    if (wire_.endTransmission(false) != 0) {            // repeated start
        bus_errors_++;
        return false;
    }
    size_t got = wire_.requestFrom(addr_, static_cast<uint8_t>(n));
    if (got != n) {
        bus_errors_++;
        while (wire_.available()) wire_.read();
        return false;
    }
    for (size_t i = 0; i < n; i++) buf[i] = wire_.read();   // register address auto-increments
    return true;
}

bool MC3479::init() {
    inits_++;
    // STANDBY first: the reset and every configuration register need it
    write(MODE, MODE_STANDBY);
    write(RESET, 0x40);                                 // force a power-on-reset sequence (up to 1 ms)
    delay(2);
    uint8_t id = 0;
    bool answered = false;
    for (int i = 0; i < 10 && !(answered = read(CHIP_ID, &id, 1)); i++) delay(1);
    if (!answered) return false;
    who_ = id;
    if (id != kChipId) return false;
    bool ok = true;
    ok &= write(MODE, MODE_STANDBY);                    // the reset leaves the part in SLEEP
    ok &= write(SR, static_cast<uint8_t>(odr_));
    // range, low-pass filter on at Fc = IDR / 4.255 (47 Hz at 200 Hz): anti-aliasing for the 50 Hz detector
    ok &= write(RANGE, static_cast<uint8_t>((range_ << 4) | 0x08 | 0x01));
    ok &= write(GPIO_CTRL, 0x0C);                       // INTN1 push-pull, active high
    ok &= write(FIFO_TH, kFifoThreshold);
    ok &= write(FIFO_CTRL, 0x20 | 0x10);                // FIFO on + reset its pointers
    ok &= write(FIFO_CTRL, 0x20 | 0x08 | 0x04);         // FIFO on (normal mode), all interrupts on INTN1, threshold irq
    ok &= write(INTR_STAT, 0x00);                       // clear and re-arm interrupts
    ok &= write(MODE, MODE_WAKE);
    if (!ok) return false;
    // 16-bit counts per g: 16384 / 8192 / 4096 / 2048 for 2 / 4 / 8 / 16 g
    static const float counts_per_g[4] = {16384.0f, 8192.0f, 4096.0f, 2048.0f};
    scale_ = 9.80665f / counts_per_g[range_];
    return true;
}

void MC3479::push(const Sample& s) {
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

int MC3479::readSamples(Sample* out, int maxSamples, uint32_t* dropped) {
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
bool MC3479::drain() {
    uint8_t st[3];                                      // FIFO_STAT, read pointer, write pointer
    if (!read(FIFO_STAT, st, sizeof st)) return false;
    // 6-bit pointers, bit 5 is a wrap flag: the difference modulo 64 is the fill level
    int count = (st[2] - st[1]) & 0x3F;
    if (count > kFifoDepth) count = kFifoDepth;
    if (st[0] & 0x02) {                                 // FIFO_FULL: new samples were being refused
        count = kFifoDepth;
        portENTER_CRITICAL(&mux_);
        dropped_++;
        portEXIT_CRITICAL(&mux_);
    }
    for (int i = 0; i < count; i++) {
        uint8_t b[6];
        // with the FIFO on, a complete 0x0D..0x12 read pops exactly one sample
        if (!read(XOUT_L, b, sizeof b)) return false;
        int16_t x = static_cast<int16_t>(b[0] | (b[1] << 8));   // 16-bit two's complement, LSB first
        int16_t y = static_cast<int16_t>(b[2] | (b[3] << 8));
        int16_t z = static_cast<int16_t>(b[4] | (b[5] << 8));
        push({x * scale_, y * scale_, z * scale_});
    }
    return write(INTR_STAT, 0x00);                      // any write clears and re-arms the threshold interrupt
}

void IRAM_ATTR MC3479::onInt(void* self) {
    BaseType_t woken = pdFALSE;
    vTaskNotifyGiveFromISR(static_cast<MC3479*>(self)->task_, &woken);
    if (woken) portYIELD_FROM_ISR();
}

void MC3479::taskEntry(void* self) { static_cast<MC3479*>(self)->run(); }

void MC3479::run() {
    // Wake on the threshold interrupt, or after ~1.5 threshold periods anyway: a missed edge
    // (INTN1 stays high until cleared) then costs a few ms, never samples.
    const TickType_t wait = pdMS_TO_TICKS(static_cast<uint32_t>(1.5f * kFifoThreshold * 1000.0f / odr_hz_) + 2);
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

bool MC3479::start(int intPin, Odr odr, Range range, UBaseType_t priority) {
    int_pin_ = intPin;
    odr_ = odr;
    range_ = range;
    odr_hz_ = odr == ODR_100 ? 100.0f : odr == ODR_250 ? 250.0f : 200.0f;
    if (xTaskCreate(taskEntry, "mc3479", 3072, this, priority, &task_) != pdPASS) return false;
    // INTN1 is open-drain active-low until init() sets it push-pull active-high: hold the line low meanwhile
    pinMode(int_pin_, INPUT_PULLDOWN);
    attachInterruptArg(digitalPinToInterrupt(int_pin_), onInt, this, RISING);
    return true;
}
