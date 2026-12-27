// AEGIS rev 2 pin map and analog front-end constants (see MotorcycleBLC.kicad_sch).
#pragma once
#include <stdint.h>

namespace board {

// I2C to the LIS2DH12 (4.7 k pull-ups on the board; SA0 = GND -> address 0x18)
constexpr int PIN_SDA = 17;
constexpr int PIN_SCL = 18;
constexpr uint8_t ACC_ADDR = 0x18;
constexpr int PIN_ACC_INT1 = 6;    // FIFO watermark
constexpr int PIN_ACC_INT2 = 7;    // unused

// VN7140AS high-side switch
constexpr int PIN_LAMP_EN = 40;    // INPUT via 10 k, 100 k pull-down; green LED D1 on this net
constexpr int PIN_HSS_SEN = 9;     // MultiSense enable
constexpr int PIN_LAMP_ISNS = 10;  // MultiSense output, 1 k to GND (ADC1)

// Analog inputs (ADC1)
constexpr int PIN_BRK_SNS = 4;     // brake wire, 100 k / 10 k divider
constexpr int PIN_VIN_SNS = 5;     // +12 V supply, 100 k / 10 k divider
constexpr int PIN_PWR_ST = 8;      // TPS2116 status: low = running from USB

constexpr float DIVIDER = 11.0f;           // (100 k + 10 k) / 10 k
constexpr float SENSE_K = 470.0f;          // VN7140AS I_OUT / I_SENSE (typ., +-20 %)
constexpr float SENSE_R = 1000.0f;         // R28
constexpr float SENSE_FAULT_MV = 2900.0f;  // VSENSEH (fault) or > ~1.3 A: both are faults for LED lamps

}  // namespace board
