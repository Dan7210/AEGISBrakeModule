// AEGIS rev 5 pin map and analog front-end constants (see MotorcycleBLC.kicad_sch).
// MCU: WCH CH32X035G8U6 (QFN-28), 48 MHz from the internal oscillator, USB device on PC16/PC17.
// Matches the rev 5 board (tools/pcbgen/design.py, U2).
#pragma once
#include <Arduino.h>

namespace board {

// I2C to the NXP MMA8451Q (4.7 k pull-ups; SA0 = GND -> address 0x1C).
// The G8U6 has I2C1 only on PC16-PC19; PC16/PC17 are USB, so I2C1 uses PC18/PC19 (partial remap 3).
// That takes the SWD debug pins: programming is over USB (ROM bootloader), not SWD.
constexpr uint32_t PIN_SDA = PC18;
constexpr uint32_t PIN_SCL = PC19;
constexpr uint8_t ACC_ADDR = 0x1C;
constexpr uint32_t PIN_ACC_INT1 = PB12;  // INT1: FIFO watermark, push-pull active high (INT2 not connected)

// VN7140AS high-side switch
constexpr uint32_t PIN_LAMP_EN = PC0;    // INPUT via 10 k, 100 k pull-down; green LED D1 on this net
constexpr uint32_t PIN_HSS_SEN = PA1;    // MultiSense enable
constexpr uint32_t PIN_LAMP_ISNS = PA5;  // MultiSense output, 1 k to GND, 10 k / 100 nF filter (ADC1_IN5)

// Analog inputs
constexpr uint32_t PIN_BRK_SNS = PA4;    // brake wire, 100 k / 10 k divider (ADC1_IN4)
constexpr uint32_t PIN_VIN_SNS = PA3;    // +12 V rail (after the SS54 series diode), 100 k / 10 k divider (ADC1_IN3)
// On USB power alone the 12 V rail is unpowered (VBUS only feeds the 5 V node), so VIN_SNS reads ~0 V.

// USB: PC16 = D-, PC17 = D+. BOOT (SW1) pulls PC17 high through 4.7 k (R20): held while USB is plugged in
// (the board unpowered otherwise), the ROM bootloader starts and the chip can be flashed over USB (wchisp).
// The console command 'bootloader' does the same from running firmware. There is no reset pin.
// USART1 (PB10 TX, PB11 RX) is on test pads TP1/TP2, unused by the firmware: a fallback console if needed.

constexpr float ADC_REF_MV = 3300.0f;      // ADC reference = VDD (XC6206 3.3 V, +-2 %)
constexpr float ADC_FULL = 4095.0f;        // 12-bit
constexpr float DIVIDER = 11.0f;           // (100 k + 10 k) / 10 k
constexpr float SENSE_K = 470.0f;          // VN7140AS I_OUT / I_SENSE (typ., +-20 %)
constexpr float SENSE_R = 1000.0f;         // R28
// VSENSEH (fault) drives MultiSense to its clamp, which reads near full scale. 2.4 V is also ~1.1 A of
// lamp current. Both are faults for an LED lamp.
constexpr float SENSE_FAULT_MV = 2400.0f;

}  // namespace board
