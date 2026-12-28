// Driver for the AEGIS rev 4 accelerometer: Tokmas "LIS2DH12TR" (LCSC C55263869).
//
// Despite its part number, the Tokmas chip is NOT register-compatible with ST's LIS2DH12: its
// register map is the MEMSIC MC3479 one (chip ID 0xA4 at 0x18, data at 0x0D-0x12, 32-sample FIFO
// at 0x2D/0x2E). Register values below are from the Tokmas LIS2DH12TR datasheet.
//
// The sensor's FIFO buffers 32 samples (160 ms at 200 Hz). A small FreeRTOS task owns the I2C bus:
// it waits for the FIFO-threshold interrupt on INTN1 (or a short timeout), drains the FIFO and queues
// the samples in a ring buffer. The main loop collects them with readSamples(), so console output or
// USB stalls cannot make it miss samples. The task also (re)initialises the sensor at start-up and
// whenever it stops answering. Same interface as the rev 3 MMA8452Q driver.
#pragma once
#include <Arduino.h>
#include <Wire.h>

class MC3479 {
public:
    enum Odr : uint8_t { ODR_100 = 0x09, ODR_200 = 0x0B, ODR_250 = 0x0C };   // SR register (0x08) values
    enum Range : uint8_t { FS_2G = 0, FS_4G = 1, FS_8G = 2, FS_16G = 3 };    // RANGE[2:0] in register 0x20

    struct Sample { float x, y, z; };   // m/s^2, sensor axes

    // addr: 0x4C with DOUT_A6 (pin 3) low, 0x6C with it high
    explicit MC3479(TwoWire& wire = Wire, uint8_t addr = 0x4C) : wire_(wire), addr_(addr) {}

    // Starts the reader task. intPin is the MCU pin wired to INTN1 (configured push-pull, active high).
    // Returns false only if the task could not be created; sensor health is reported by ok().
    bool start(int intPin, Odr odr = ODR_200, Range range = FS_8G, UBaseType_t priority = 5);

    // Moves up to maxSamples queued samples into out. Returns the count.
    // *dropped (optional) receives samples lost since the last call (ring full or sensor FIFO overflow).
    int readSamples(Sample* out, int maxSamples, uint32_t* dropped = nullptr);

    // Asks the task to re-initialise the sensor (e.g. after implausible data).
    void requestReinit() { reinit_ = true; }

    bool ok() const { return ok_; }
    uint8_t whoAmI() const { return who_; }      // chip ID register; 0xA4 when healthy
    float odrHz() const { return odr_hz_; }
    uint32_t busErrors() const { return bus_errors_; }
    uint32_t inits() const { return inits_; }

    static constexpr uint8_t kChipId = 0xA4;

private:
    static void taskEntry(void* self);
    static void IRAM_ATTR onInt(void* self);
    void run();
    bool init();
    bool drain();
    bool write(uint8_t reg, uint8_t val);
    bool read(uint8_t reg, uint8_t* buf, size_t n);
    void push(const Sample& s);

    TwoWire& wire_;
    uint8_t addr_;
    int int_pin_ = -1;
    Odr odr_ = ODR_200;
    Range range_ = FS_8G;
    float scale_ = 0;          // m/s^2 per count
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

    static constexpr int kFifoDepth = 32;
    static constexpr uint8_t kFifoThreshold = 4;   // interrupt every 4 samples (20 ms at 200 Hz)

    // registers
    static constexpr uint8_t MODE = 0x07, SR = 0x08, FIFO_STAT = 0x0A, XOUT_L = 0x0D, INTR_STAT = 0x14,
                             CHIP_ID = 0x18, RESET = 0x1C, RANGE = 0x20, FIFO_CTRL = 0x2D, FIFO_TH = 0x2E,
                             GPIO_CTRL = 0x33;
    static constexpr uint8_t MODE_WAKE = 0x01, MODE_STANDBY = 0x03;
};
