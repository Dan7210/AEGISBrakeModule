# AEGIS firmware: engine-braking brake light

This is firmware for the WCH CH32X035G8U6 on the AEGIS rev 5 board (branch `rev5-ch32x035`; the rev 4 ESP32-C3 firmware is on `rev4-cost-size`). It lights the brake lamp when the motorcycle slows hard enough to be engine braking. The board can be mounted at any angle.

```
firmware/
  platformio.ini            PlatformIO project (WCH Arduino core on the CH32X035G8U6)
  src/main.cpp              I/O, safety interlocks, serial console, persistence
  src/pins.h                pin map and analog scaling for the rev 5 board
  src/settings.h            thresholds and mounting calibration, in the 1 KB EEPROM page in flash
  lib/mma8451q/             accelerometer driver: NXP MMA8451Q (200 Hz, 14-bit, ±8 g, 32-sample FIFO)
  lib/brake_detector/       the detection algorithm: pure C++, no Arduino
  lib/tinyfmt/              small printf with float support for the console (newlib-nano's float printf costs 17 KB)
  test_host/sim_test.cpp    simulated rides used to test the algorithm on a PC
  test_host/fmt_test.cpp    checks lib/tinyfmt against the C library's snprintf
```

## Wiring behaviour

- **J1** is three solder pads for the harness: switched +12 V, GND and the brake-lamp wire.
- +12 V passes a fuse and an SS54 series Schottky before it reaches the 12 V rail. The diode blocks reverse battery, and it stops the bike's brake switch from back-feeding the 12 V input through the VN7140AS when the rider brakes.
  - When the rider brakes, the bike's brake switch powers that wire.
  - When AEGIS detects engine braking, it drives the same wire from +12 V through the VN7140AS.
- The firmware reads the brake-wire voltage (`BRK_SNS`) for two purposes:
  1. **To learn the mounting.** A high wire while AEGIS is *not* driving it means the rider is braking.
  2. **To check its own output.** If AEGIS drives the wire and it doesn't rise, that counts as a fault.

## How detection works

1. **Filtering.**
   - The accelerometer runs at 200 Hz in high-resolution mode: it averages oversampled readings over each 5 ms output period, which damps vibration above 100 Hz before it can alias.
   - Each axis then passes through a 2 Hz Butterworth low-pass. This removes engine vibration and road noise.
   - Decisions are made at 50 Hz.
2. **"Up" from gravity.**
   - Whenever the filtered signal stays steady for 1.5 s, its mean is taken as gravity. This happens when stopped or riding at constant speed.
   - The learned |g| also absorbs the sensor's zero-g offset.
3. **"Forward" from the rider's own braking.**
   - While the rider brakes, deceleration appears in the horizontal plane, pointing backwards.
   - Several such events are combined: about 2 s of braking above 1.2 m/s², in a consistent direction.
   - Only the part of a brake event that actually decelerates counts. Holding the brake at a standstill (at a light, on flat ground or a hill) gives no deceleration, so those samples are below the 1.2 m/s² floor and are ignored; an event with less than 0.3 s of real deceleration is dropped entirely.
   - The result fixes both the forward axis and its sign. Sign ambiguity is the usual weakness of accelerometer auto-calibration.
   - Roll about the forward axis does not matter, so any mounting works.
   - **The lamp is never driven until this calibration is complete.**
   - The calibration (up and forward) is saved to flash: once as soon as it's first learned, then at most once a minute. It's loaded at power-up, so the bike doesn't have to re-learn it every time you turn the ignition on.
4. **Remount detection.**
   - If steady gravity moves more than 25° from the stored "up", calibration restarts. No road is steep enough to cause that.
   - It also restarts after three consecutive rider-braking events that disagree with the stored forward axis by more than 35°.
5. **Grade compensation.**
   - Longitudinal deceleration is `-(f · forward) - bias`.
   - The bias absorbs road slope (a 10 % grade reads as about 1 m/s²) and the sensor offset.
   - It is tracked quickly when the signal is steady and slowly when the change is small.
   - It is frozen during real acceleration or deceleration, and while the lamp is on.
6. **Decision.** The thresholds follow the UN R13-H rules for regenerative-braking stop lamps:

   | Rule | Default |
   |---|---|
   | Switch on | ≥ **1.3 m/s²** held for 0.25 s |
   | Switch off | < **0.7 m/s²** for 0.4 s |
   | Minimum pulse | 1 s |
   | Maximum continuous on-time | 15 s; after that the bias re-baselines (assumed to be a long hill) |

   There are also two inhibits:
   - **Onset-rate gate.** Deceleration must rise by at least 0.6 m/s² within about 1 s. Closing the throttle does that; rolling onto a downhill or over a crest does not.
   - **Hard-cornering inhibit.** No new trigger while |f| exceeds g by more than 3 m/s². That is about a 42° lean, or a large bump.

## Safety interlocks (main.cpp)

- **At boot:**
  - `LAMP_EN` is driven low first. R27 holds it low during reset.
- **The lamp is driven only when all of these hold:**
  - The detector requests it.
  - The accelerometer is healthy: its WHO_AM_I (0x1A) is correct, data is fresher than 100 ms, the output is not stuck, and the 1 s mean magnitude is plausible.
  - VIN is between 8 V and 16.5 V. VIN is measured on the 12 V rail, after the SS54, so it reads about 0.4 V below the battery.
  - On USB power alone the 12 V rail is unpowered (VBUS only feeds the 5 V node), so the supply check keeps the lamp off. `status` shows "power from USB only".
- **Output faults:**
  - A fault is one of:
    - MultiSense at its fault clamp, or above about 1.1 A (2.4 V on the 3.3 V ADC).
    - The brake wire not rising while AEGIS drives it.
  - Either one switches the output off for 10 s.
  - Three faults latch the output off until the next power cycle, or until `clearfault`.
- **Watchdog:**
  - The 2 s independent watchdog resets the chip if the loop stalls. The lamp then goes off through the pull-down.
- **Accelerometer recovery:**
  - The driver is polled from the main loop. The sensor's FIFO raises INT1 every 4 samples; the driver drains it and queues the samples (64 samples, 320 ms). The FIFO holds 160 ms, so a slow loop pass (console output, a flash write) costs no samples. The FIFO itself holds another 160 ms. `status` shows dropped samples.
  - On I2C errors, or when no data arrives for 100 ms, the sensor is re-initialised, at most once per second. The lamp stays off meanwhile.

## Building and flashing

```
pio run                 # build
pio run -t upload       # flash over USB with wchisp; the chip must be in its ROM bootloader first (see BOOT below)
pio device monitor      # console (USB CDC serial)
```

- **Toolchain:** the Community-PIO-CH32V platform with WCH's Arduino core, both pinned in `platformio.ini`. Core 1.0.8 (2026-12-23) is the first with USB CDC serial on the CH32X035.
- **Three build flags the PlatformIO build of that core misses** are set in `platformio.ini`: the 48 MHz clock (USB needs it), and the flash and RAM sizes the EEPROM library links against.
- **Windows:** the toolchain checkout has very long paths. If PlatformIO fails to install it with "Filename too long", enable git long paths (`git config --global core.longpaths true`) and retry.
- **BOOT:** there is no reset pin or button. Two ways into the ROM USB bootloader:
  - **Blank or broken firmware:** with 12 V off, hold BOOT (SW1) while plugging in USB, then release it. SW1 pulls PC17, the USB D+ line, high through 4.7 k (R20).
  - **Running firmware:** type `bootloader` on the console. The board restarts into the bootloader; run `pio run -t upload`.
- **Pin map (U2, CH32X035G8U6, QFN-28):** LAMP_EN PC0, HSS_SEN PA1, VIN_SNS PA3, BRK_SNS PA4, LAMP_ISNS PA5, ACC_INT1 PB12, I2C SCL PC19 / SDA PC18, USB D- PC16 / D+ PC17. USART1 (PB10 TX, PB11 RX) goes to test pads TP1/TP2, with GND and 3V3 on TP3/TP4; the firmware doesn't use it.
- **Pins:** I2C is on PC18/PC19, the SWD pins, because the G8U6 has I2C1 nowhere else that isn't USB. There is no SWD debugging; programming is over USB only.
- **Not yet run on hardware.** The port builds and the host tests pass, but nothing has run on a CH32X035 yet. On the first board check that:
  - USB enumerates as a serial port;
  - `status` shows WHO_AM_I 0x1A, no dropped samples and no I2C errors;
  - settings survive a reboot;
  - the `cpu:` line shows the detector well under 5000 us per sample (one sample period). It uses soft float.

- PlatformIO on Windows can fail with `CreateProcess: No such file or directory`. This happens when the project or `PLATFORMIO_CORE_DIR` sits in a deep path: the compiler command line exceeds the Windows limit. Build from a short path to fix it.
- **Current build size:** flash 46.1 KB of 62 KB (73 %), RAM 6.2 KB of 20 KB (31 %). The last 1 KB of flash holds the settings.

## Console commands

Use the USB-C port with any serial terminal (USB CDC; the baud rate is ignored).

| Command | Action |
|---|---|
| `status` | calibration state, axes, live deceleration, VIN, brake wire, lamp current, faults |
| `stream on` / `stream off` | 10 Hz CSV for logging rides: `ms,fx,fy,fz,decel,bias,lamp,cal,brk_v,vin_v,lamp_a` |
| `cal reset` | forget the mounting and learn it again |
| `fwd +x` … `fwd -z` | set the forward axis by hand, if you know how the board is mounted |
| `set on 1.3`, `set off 0.7`, `set maxon 15` | thresholds (persist) |
| `enable` / `disable` | engine-brake detection on or off (persists) |
| `test 2` | drive the lamp for 2 s (needs 12 V) |
| `bootloader` | restart into the ROM USB bootloader, for `pio run -t upload` |
| `clearfault`, `defaults`, `factory`, `reboot` | |

## First ride

1. Power the bike and leave it still for about 2 s. "Up" is learned.
2. Ride and brake normally with the lever or pedal a few times, at least 3 firm stops in a straight line.
3. `status` should then say `calibration: ready`. From that point, engine braking lights the lamp.

## Host simulation tests

The detector is tested against synthetic rides. The simulation includes:
- a random sensor orientation;
- accelerometer offset, noise and 12-bit ±8 g quantisation, sampled at 200 Hz;
- engine vibration and potholes;
- slopes, crests and leaned corners;
- rider braking, gear shifts, coasting and acceleration.

```
cd test_host
c++ -std=c++17 -O2 -I../lib/brake_detector sim_test.cpp ../lib/brake_detector/brake_detector.cpp -o sim_test && ./sim_test
```

`zig c++` or `g++` both work. The console formatter has its own test:

```
c++ -std=c++17 -O2 -I../lib/tinyfmt fmt_test.cpp ../lib/tinyfmt/tinyfmt.cpp -o fmt_test && ./fmt_test
```

Current results:

| Test | Result |
|---|---|
| 40 random mountings, including flat, vertical and upside-down | all calibrate; forward axis within 3.6°; no missed events; worst onset 0.47 s; worst release 0.73 s; 1.0 s of false-on in total across all 40 rides |
| Downhill entry, hill crest, 45° lean, upshifts, rough road, gentle coast | lamp stays dark |
| Engine braking at 1.6 to 3 m/s², on an 8 % downhill, mid-corner, on a rough road | lamp lights within 0.44 s |
| Remount | the new mounting is re-learned to within 1.5° |
| Before calibration | the lamp is never driven |
| Brake held at a stop, flat and ±10–15 % grades | standstill holds alone never calibrate; stops that end in a 20 s hold learn the same axis as stops without it; lamp never driven while stopped |

## Known limitations

- **No speed sensor.**
  - A sudden and sustained steep downhill entered quickly can look like deceleration. The onset gate and 15 s timeout limit the effect.
  - A uphill can hide mild engine braking. This fails safe: the lamp stays dark.
- **Thresholds are deceleration-based.**
  - Light engine braking in top gear may stay below 1.3 m/s² and will not light the lamp. That is by design, and matches R13-H.
  - Lower `set on` if you want more sensitivity.
- **Not yet tested on a real motorcycle.**
  - Log a few rides with `stream on` and check the decel trace before trusting it.
- **Hardware to verify on the bench:** see the checklist under Building and flashing.

## Sources

- **UN R13-H regenerative-braking stop-lamp rule** (≥ 1.3 m/s² on, < 0.7 m/s² off):
  - [ECE/TRANS/WP.29/GRRF/2010/10](https://digitallibrary.un.org/record/675284/files/%5BE_%5DECE_TRANS_WP.29_GRRF_2010_10-EN.pdf)
  - [GRRF/2008/22](https://digitallibrary.un.org/record/635155/files/%5BE_%5DECE_TRANS_WP.29_GRRF_2008_22-EN.pdf)
  - [EU 2026/502](https://eur-lex.europa.eu/eli/reg/2026/502/oj/eng)
- **Accelerometer-based brake lights, slope and orientation handling** (patents):
  - [US 12066301](https://patents.justia.com/patent/12066301)
  - [US 9599633](https://patents.google.com/patent/US9599633)
  - [US 10363865](https://patents.justia.com/patent/10363865)
  - [US 11046241](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11046241)
  - [US 7649447](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7649447)
  - [US 10315559](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10315559)
- **IMU mounting auto-calibration on two-wheelers:**
  - [PMC7036771](https://pmc.ncbi.nlm.nih.gov/articles/PMC7036771)
  - [arXiv 2007.10543](https://arxiv.org/pdf/2007.10543)
  - [SAE 2024-26-0014](https://saemobilus.sae.org/papers/calibration-inertial-measurement-unit-impact-antilock-braking-system-performance-2024-26-0014)
- **Accelerometer register map:** NXP MMA8451Q datasheet, Rev. 10.3 (WHO_AM_I 0x1A, I2C 0x1C with SA0 low, FIFO in F_SETUP 0x09).
- **CH32X035:** WCH CH32X035 datasheet; the [openwch Arduino core](https://github.com/openwch/arduino_core_ch32) (USB CDC, EEPROM, IWatchdog, Wire pin maps).
- **CH32X035 USB bootloader entry** (PC17 pulled high at power-on): [ch32x035 experiments](https://github.com/Nable80/ch32x035_experiments) and community reports. The rev 5 board follows it (SW1 + R20 on PC17). Software entry: `SystemReset_StartMode(Start_Mode_BOOT)` in WCH's CH32X035 core.
