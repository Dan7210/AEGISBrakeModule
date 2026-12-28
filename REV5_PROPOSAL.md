# AEGIS rev 5 proposal: cheaper MCU with USB programming, fewer Extended parts

Status: **implemented** on branch `rev5-ch32x035` (2026-12-28): option 2, the CH32X035G8U6. The board is `MotorcycleBLC/`, the firmware port `firmware/`, the enclosure `mechanical/`. The proposal below is kept as written.

## Decided (your answers to the first draft)

| Item | Decision |
|---|---|
| F1 fuse | Keep it on the board (Extended, worth it) |
| U1 lamp driver | Keep the VN7140AS (Extended) |
| U8 accelerometer | Keep the MMA8451Q (Extended; the only fee-free accelerometer is the $19.81 MPU-6050) |
| USB | Keep it for programming and the console. Not necessarily USB-C. No separate programming pads |
| D3/D4 TVS | JLC's Preferred SMBJ20CA `C19077576`: same part, fee-free. Fallback SMBJ22CA `C19077577` |
| Power | No buck converter or inductor (see below) |
| Enclosure | Redesign after the board |

That leaves three Extended parts for certain: F1, U1 and U8. **The open question is the MCU and the USB connector.**

## The constraints, from JLC's full fee-free lists

I downloaded all 351 Basic and 1,235 Preferred Extended parts:
- **No USB connector of any kind is fee-free.** A connector adds one Extended fee ($3.09 per order) whichever type it is. The only way to avoid that fee is to have no connector part (see the connector options below).
- **Only two fee-free MCUs have USB:**
  - **STM32F103C8T6**: its ROM bootloader is serial-only, so a blank chip can't be programmed over USB.
  - **STM32L151C8T6**: $9, with 443 in stock.
- **A fee-free USB-to-serial bridge does exist: the CP2102-GMR.** With it, any MCU that has a serial ROM bootloader can be programmed over USB from blank.

So "USB programming from a blank chip" either costs one extra Extended fee for an MCU with a USB bootloader, or $2.19 per board for the CP2102 bridge.

## Power (all options)

A linear regulator is enough at about 25 mA. On USB alone the 3.3 V rail must also work, which rules out the LM317 from the first draft: it has about 2 V of dropout from 5 V.

The proposal, all Basic parts:
- **L78M05** `C58069`, 35 V input, DPAK: 12 V rail → 5 V.
- **Two B5819W** `C8598`: OR the 78M05 output and USB VBUS onto a 5 V node.
- **XC6206P332** `C5446`: 5 V node → 3.3 V, 0.25 V dropout.

The 35 V input rating covers the TVS clamp (32.4 V). VBUS no longer feeds the 12 V rail, so VIN_SNS reads 0 V on USB alone. That is cleaner than rev 4's 4.6 V.

Removed: U4, L1, C1, C2, C13, R34 and R35 (two Extended fees).

## MCU options

All of these are "Economic and Standard" at JLC and have visible leads or QFN pads, so no X-ray. Prices are at 5-board quantity; "fees" counts every Extended part on the board.

| | MCU (+ what it needs) | USB programming from a blank chip | Extended fees | Est. total, 5 boards | Firmware |
|---|---|---|---:|---:|---|
| **1** | **STM32F072C8T6** `C80488`, $2.38, LQFP-48. 64 KB / 16 KB, Cortex-M0 48 MHz. No crystal (crystal-less USB) | **Yes:** ST's ROM DFU bootloader. Hold BOOT, plug in USB, flash with STM32CubeProgrammer or dfu-util | 5 | ≈ $65 | Arduino (stm32duino), USB CDC for the console. Moderate port |
| **2** | **CH32X035G8U6** `C7437027`, $0.42, QFN-28. 62 KB / 20 KB, RISC-V 48 MHz. No crystal | **Yes:** WCH's ROM USB bootloader, flashed with `wchisp` or WCHISPTool | 5 | ≈ **$55** | WCH Arduino core or the PlatformIO CH32V platform. Less mature: USB CDC support needs checking first. Larger port |
| **3** | **STM32F030C8T6** `C23922` (Preferred) + **CP2102-GMR** `C6568` (Preferred), $1.02 + $2.19 | **Yes:** CP2102 USB-serial with automatic BOOT0/RESET, like an Arduino. Flash with stm32flash or STM32CubeProgrammer | 4 | ≈ $66 | Arduino (stm32duino), console on the UART through the CP2102. Moderate port |
| **4** | **ESP32-C3FH4** bare chip `C2858491`, $1.91, QFN-32 + a 40 MHz crystal (Extended) | **Yes:** the same USB-Serial/JTAG ROM download as today | 6 | ≈ $67 | **Unchanged** (same chip as the rev 4 module) |
| **5** | **RP2040** `C2040`, $1.00, QFN-56 + W25Q128 flash (Basic, $2.09) + 12 MHz crystal (Basic) | **Yes:** UF2 drag-and-drop from ROM | 5 | ≈ $69 | Arduino-Pico (mature). Moderate port |
| **6** | **STM32F103C8T6** `C8734` (Preferred), $1.45 + 8 MHz crystal (Basic) + 1.5 kΩ D+ pull-up | **No.** A USB bootloader has to be flashed once over serial or SWD, which needs pads | 4 | ≈ $58 | Arduino (stm32duino), USB CDC. Moderate port |
| ref | ESP32-C3-WROOM-02 module (as rev 4), with the new power and TVS | Yes | 5 | ≈ $68 | Unchanged. The BOM tool's "difficult component" review stays |

Rev 4 was quoted $79.89. The totals include setup $8.24, stencil $1.55, nitrogen $0.91, SMT about $1.45, the PCB at $3.05 and a USB-C connector. They are estimates from JLC's prices today.

Rejected:
- **STM32F042F6P6** (USB DFU, TSSOP-20): only 32 KB flash and 6 KB RAM, which is tight for Arduino plus USB. $2.31, low stock.
- **ATmega32U4:** $4.94–5.87 and 2.5 KB RAM.
- **CH552:** 8051, too small.
- **STM32G0B1:** $5–6.

### Recommendation: option 1, STM32F072C8T6

- **Programming:** it is the only option that takes USB programming from a blank chip with ST's own ROM bootloader and toolchain. You don't need a bridge chip or a crystal.
- **Size:** 64 KB of flash and 16 KB of RAM are comfortable for the existing firmware. The LQFP-48 has visible leads.
- **The two buttons map directly:** BOOT drives BOOT0 and RESET drives NRST.
- **The console:** it becomes a USB CDC serial port, exactly like today's `pio device monitor`.

**Option 2 (CH32X035) is about $10 cheaper per order** and has the same features on paper. But WCH's Arduino and USB support is younger, so I'd want to prove a USB CDC build compiles and enumerates before committing the layout. If you'd rather optimise cost and accept that risk, it is the pick.

**Option 4 (bare ESP32-C3)** keeps the firmware exactly as it is, for about $2 more than option 1. It's also worth considering if you'd rather not port at all. The bare chip should avoid the module's "difficult component" review, but I can't confirm that until the BOM tool sees it.

## USB connector options (independent of the MCU)

| Connector | Cost | Notes |
|---|---|---|
| **USB-C, HRO TYPE-C-31-M-12** (current) | $0.19 + $3.09 fee | Known footprint and JLC model. Needs the two 5.1 kΩ CC resistors |
| Micro-USB B (e.g. SHOU HAN MicroXNJ `C404969`) | $0.04 + $3.09 fee | Saves about $0.75 per order, but it's a weaker connector |
| PCB-edge USB-A plug (copper fingers on a board tab) | **$0 parts, no fee** | Saves about $4 per order. Needs a 2.0 mm board for a snug fit, which costs extra on the PCB. Awkward to use inside the enclosure, unless it's a snap-off tab that you remove after programming |

I recommend **keeping USB-C**: it's proven on rev 4, and the fee is the same for any real connector.

## Board

The ESP32 module (18 × 20 mm plus its antenna keep-out) and the buck section go, so I expect the board to come out smaller than 52 × 38 mm. The layout will decide. Everything stays on the top side, and Economic assembly only.

## Firmware port (options 1, 2, 3, 5, 6)

- **No changes:** the detector library, the console commands and the safety interlocks.
- **Settings:** ESP32 Preferences → flash-page EEPROM emulation.
- **Watchdog:** ESP task watchdog → the MCU's independent watchdog.
- **ADC:** `analogReadMilliVolts` → `analogRead` against the internal reference. The 3.3 V range changes the divider scaling.
- **Accelerometer task:** the FreeRTOS reader task becomes an interrupt flag with the FIFO drained from the main loop. The 32-sample FIFO gives 160 ms of slack.
- **Rebuild and re-run the host simulation** after the port.

## Decisions for you

1. **MCU:** option 1 STM32F072C8T6 (recommended), option 2 CH32X035 (cheapest, toolchain risk), option 4 bare ESP32-C3 (no port), or another from the table?
2. **Connector:** keep USB-C (recommended), micro-USB, or a PCB-edge USB-A tab?
