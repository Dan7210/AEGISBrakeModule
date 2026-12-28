// NXP MMA8451Q driver for AEGIS rev 5 (LCSC C118083, QFN-16 3x3).
//
// 14-bit output and a 32-sample FIFO. The driver is polled from the main loop: poll() drains the
// FIFO when the watermark interrupt on INT1 has fired (or after a short timeout, in case an edge
// was missed) and queues the samples in a ring buffer, which the loop collects with readSamples().
// The FIFO holds 160 ms at 200 Hz, so a slow loop pass (console output, a flash write) costs no
// samples. poll() also (re)initialises the sensor, at start-up and whenever it stops answering.
// Register values are from the NXP MMA8451Q datasheet (Rev. 10.3).
#pragma once
#include <Arduino.h>
#include <Wire.h>

class MMA8451Q {
public:
    enum Odr : uint8_t { ODR_400 = 1, ODR_200 = 2, ODR_100 = 3 };   // CTRL_REG1 DR[2:0]
    enum Range : uint8_t { FS_2G = 0, FS_4G = 1, FS_8G = 2 };       // XYZ_DATA_CFG FS[1:0]

    struct Sample { float x, y, z; };   // m/s^2, sensor axes

    // addr: 0x1C with SA0 (pin 7) low, 0x1D with it high
    explicit MMA8451Q(TwoWire& wire = Wire, uint8_t addr = 0x1C) : wire_(wire), addr_(addr) {}

    // Attaches the INT1 interrupt (FIFO watermark, push-pull active high) and initialises the sensor.
    // Sensor health is reported by ok(); poll() keeps retrying if the first init fails.
    void start(uint32_t intPin, Odr odr = ODR_200, Range range = FS_8G);

    // Call from the main loop as often as possible.
    void poll();

    // Moves up to maxSamples queued samples into out. Returns the count.
    // *dropped (optional) receives samples lost since the last call (ring full or sensor FIFO overflow).
    int readSamples(Sample* out, int maxSamples, uint32_t* dropped = nullptr);

    // Asks for the sensor to be re-initialised (e.g. after implausible data).
    void requestReinit() { reinit_ = true; }

    bool ok() const { return ok_; }
    uint8_t whoAmI() const { return who_; }      // 0x1A when healthy
    float odrHz() const { return odr_hz_; }
    uint32_t busErrors() const { return bus_errors_; }
    uint32_t inits() const { return inits_; }

    static constexpr uint8_t kWhoAmIValue = 0x1A;

private:
    static void onInt();
    bool init();
    bool drain();
    bool write(uint8_t reg, uint8_t val);
    bool read(uint8_t reg, uint8_t* buf, size_t n);
    void push(const Sample& s);

    TwoWire& wire_;
    uint8_t addr_;
    Odr odr_ = ODR_200;
    Range range_ = FS_8G;
    float scale_ = 0;          // m/s^2 per 14-bit count
    float odr_hz_ = 200;

    bool ok_ = false;
    bool reinit_ = false;
    uint8_t who_ = 0;
    uint32_t bus_errors_ = 0;
    uint32_t inits_ = 0;
    int failures_ = 0;
    uint32_t retry_at_ms_ = 0;     // next init attempt after a failure
    uint32_t last_drain_ms_ = 0;
    uint32_t wait_ms_ = 32;        // drain at least this often, interrupt or not

    static volatile bool int_flag_;

    static constexpr int kRing = 64;   // 320 ms at 200 Hz
    Sample ring_[kRing];
    int head_ = 0, tail_ = 0;
    uint32_t dropped_ = 0;

    static constexpr int kFifoDepth = 32;
    static constexpr uint8_t kFifoWatermark = 4;   // interrupt every 4 samples (20 ms at 200 Hz)

    // registers
    static constexpr uint8_t F_STATUS = 0x00, OUT_X_MSB = 0x01, F_SETUP = 0x09, WHO_AM_I = 0x0D,
                             XYZ_DATA_CFG = 0x0E, CTRL_REG1 = 0x2A, CTRL_REG2 = 0x2B, CTRL_REG3 = 0x2C,
                             CTRL_REG4 = 0x2D, CTRL_REG5 = 0x2E;
};
