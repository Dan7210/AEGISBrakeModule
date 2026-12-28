// AEGIS rev 4 pin map and analog front-end constants (see MotorcycleBLC.kicad_sch).
// MCU: ESP32-C3-WROOM-02-N4. Strapping pins: IO2 and IO8 have 10 k pull-ups, IO9 is the BOOT button.
#pragma once
#include <stdint.h>

namespace board {

// I2C to the Tokmas LIS2DH12TR (MC3479 register set; 4.7 k pull-ups; DOUT_A6 = GND -> address 0x4C)
constexpr int PIN_SDA = 5;
constexpr int PIN_SCL = 6;
constexpr uint8_t ACC_ADDR = 0x4C;
constexpr int PIN_ACC_INT1 = 7;    // INTN1: FIFO threshold, set push-pull active high by the driver (INTN2 not connected)

// VN7140AS high-side switch
constexpr int PIN_LAMP_EN = 10;    // INPUT via 10 k, 100 k pull-down; green LED D1 on this net
constexpr int PIN_HSS_SEN = 8;     // MultiSense enable (also a strapping pin: R32 pulls it high at reset)
constexpr int PIN_LAMP_ISNS = 3;   // MultiSense output, 1 k to GND (ADC1_CH3)

// Analog inputs (ADC1)
constexpr int PIN_BRK_SNS = 1;     // brake wire, 100 k / 10 k divider (ADC1_CH1)
constexpr int PIN_VIN_SNS = 4;     // +12 V rail (after the SS54 series diode), 100 k / 10 k divider (ADC1_CH4)
// IO0 is spare. USB-only power is seen on VIN_SNS: VBUS reaches the 12 V rail through a B5819W (~4.6 V).

constexpr float DIVIDER = 11.0f;           // (100 k + 10 k) / 10 k
constexpr float SENSE_K = 470.0f;          // VN7140AS I_OUT / I_SENSE (typ., +-20 %)
constexpr float SENSE_R = 1000.0f;         // R28
// The ESP32-C3 ADC reads up to ~2.5 V at 11 dB. VSENSEH (fault) drives the pin to its clamp, so it reads
// full scale; 2.4 V is also ~1.1 A of lamp current. Both are faults for an LED lamp.
constexpr float SENSE_FAULT_MV = 2400.0f;

}  // namespace board
