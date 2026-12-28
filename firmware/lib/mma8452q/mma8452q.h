// NXP MMA8452Q driver for AEGIS rev 3.
//
// The MMA8452Q has no FIFO (unlike the rev 2 LIS2DH12), so a small FreeRTOS task
// owns the I2C bus: it waits for the data-ready interrupt on INT1, reads every
// sample and queues it in a ring buffer. The main loop drains the ring with
// readSamples(), so console output or USB stalls cannot make it miss samples.
// The task also (re)initialises the sensor, at start-up and whenever it stops
// answering. Register values are from the NXP MMA8452Q datasheet (Rev. 10).
#pragma once
#include <Arduino.h>
#include <Wire.h>

class MMA8452Q {
public:
    enum Odr : uint8_t { ODR_400 = 1, ODR_200 = 2, ODR_100 = 3 };   // CTRL_REG1 DR[2:0]
    enum Range : uint8_t { FS_2G = 0, FS_4G = 1, FS_8G = 2 };       // XYZ_DATA_CFG FS[1:0]

    struct Sample { float x, y, z; };   // m/s^2, sensor axes

    explicit MMA8452Q(TwoWire& wire = Wire, uint8_t addr = 0x1C) : wire_(wire), addr_(addr) {}

    // Starts the reader task. intPin is the MCU pin wired to INT1 (data ready, active high).
    // Returns false only if the task could not be created; sensor health is reported by ok().
    bool start(int intPin, Odr odr = ODR_200, Range range = FS_8G, UBaseType_t priority = 5);

    // Moves up to maxSamples queued samples into out. Returns the count.
    // *dropped (optional) receives samples lost since the last call (ring full or sensor overwrite).
    int readSamples(Sample* out, int maxSamples, uint32_t* dropped = nullptr);

    // Asks the task to re-initialise the sensor (e.g. after implausible data).
    void requestReinit() { reinit_ = true; }

    bool ok() const { return ok_; }
    uint8_t whoAmI() const { return who_; }
    float odrHz() const { return odr_hz_; }
    uint32_t busErrors() const { return bus_errors_; }
    uint32_t inits() const { return inits_; }

    static constexpr uint8_t kWhoAmIValue = 0x2A;

private:
    static void taskEntry(void* self);
    static void IRAM_ATTR onInt(void* self);
    void run();
    bool init();
    bool write(uint8_t reg, uint8_t val);
    bool read(uint8_t reg, uint8_t* buf, size_t n);
    void push(const Sample& s);

    TwoWire& wire_;
    uint8_t addr_;
    int int_pin_ = -1;
    Odr odr_ = ODR_200;
    Range range_ = FS_8G;
    float scale_ = 0;          // m/s^2 per 12-bit count
    float odr_hz_ = 200;
    TaskHandle_t task_ = nullptr;

    volatile bool ok_ = false;
    volatile bool reinit_ = false;
    volatile uint8_t who_ = 0;
    volatile uint32_t bus_errors_ = 0;
    volatile uint32_t inits_ = 0;

    static constexpr int kRing = 64;   // 320 ms at 200 Hz
    Sample ring_[kRing];
    volatile int head_ = 0, tail_ = 0;
    volatile uint32_t dropped_ = 0;
    portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;

    // registers
    static constexpr uint8_t STATUS = 0x00, OUT_X_MSB = 0x01, WHO_AM_I = 0x0D, XYZ_DATA_CFG = 0x0E,
                             CTRL_REG1 = 0x2A, CTRL_REG2 = 0x2B, CTRL_REG3 = 0x2C, CTRL_REG4 = 0x2D,
                             CTRL_REG5 = 0x2E;
};
