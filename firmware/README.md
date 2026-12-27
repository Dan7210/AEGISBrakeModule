# AEGIS firmware: engine-braking brake light

This is firmware for the ESP32-S3 on the AEGIS rev 2 board. It lights the brake lamp when the motorcycle slows hard enough to be engine braking. The board can be mounted at any angle.

```
firmware/
  platformio.ini            PlatformIO project (Arduino on ESP32-S3-MINI-1-N8)
  src/main.cpp              I/O, safety interlocks, serial console, persistence
  src/board.h               pin map and analog scaling for rev 2
  src/settings.h            NVS storage of thresholds and mounting calibration
  lib/lis2dh12/             accelerometer driver (400 Hz, HR 12-bit, ±8 g, FIFO + INT1)
  lib/brake_detector/       the detection algorithm: pure C++, no Arduino
  test_host/sim_test.cpp    simulated rides used to test the algorithm on a PC
```

## Wiring behaviour

- **J5** carries switched +12 V and GND.
- **J6** carries the brake-lamp wire.
  - When the rider brakes, the bike's brake switch powers that wire.
  - When AEGIS detects engine braking, it drives the same wire from +12 V through the VN7140AS.
- The firmware reads the brake-wire voltage (`BRK_SNS`) for two purposes:
  1. **To learn the mounting.** A high wire while AEGIS is *not* driving it means the rider is braking.
  2. **To check its own output.** If AEGIS drives the wire and it doesn't rise, that counts as a fault.

## How detection works

1. **Filtering.**
   - The sensor's high-resolution mode has a bandwidth of ODR/9, about 44 Hz, which acts as the anti-alias filter.
   - Each axis then passes through a 2 Hz Butterworth low-pass. This removes engine vibration and road noise.
   - Decisions are made at 50 Hz.
2. **"Up" from gravity.**
   - Whenever the filtered signal stays steady for 1.5 s, its mean is taken as gravity. This happens when stopped or riding at constant speed.
   - The learned |g| also absorbs the sensor's zero-g offset.
3. **"Forward" from the rider's own braking.**
   - While the rider brakes, deceleration appears in the horizontal plane, pointing backwards.
   - Several such events are combined: about 2 s of braking above 1.2 m/s², in a consistent direction.
   - The result fixes both the forward axis and its sign. Sign ambiguity is the usual weakness of accelerometer auto-calibration.
   - Roll about the forward axis does not matter, so any mounting works.
   - **The lamp is never driven until this calibration is complete.**
   - The calibration is saved to flash.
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
  - The accelerometer is healthy: WHO_AM_I is correct, data is fresher than 100 ms, the output is not stuck, and the 1 s mean magnitude is plausible.
  - VIN is between 8 V and 16.5 V.
- **Output faults:**
  - A fault is one of:
    - MultiSense at its fault clamp, or above about 1.3 A.
    - The brake wire not rising while AEGIS drives it.
  - Either one switches the output off for 10 s.
  - Three faults latch the output off until the next power cycle, or until `clearfault`.
- **Watchdog:**
  - A 2 s task watchdog resets the chip if the loop stalls. The lamp then goes off through the pull-down.
- **Accelerometer recovery:**
  - On I2C errors, the accelerometer is re-initialised once per second. The lamp stays off meanwhile.

## Building and flashing

```
pio run                 # build
pio run -t upload       # flash over the USB-C port (hold BOOT, tap RESET if it does not enter download mode)
pio device monitor      # console at 115200
```

- PlatformIO on Windows can fail with `CreateProcess: No such file or directory`. This happens when the project or `PLATFORMIO_CORE_DIR` sits in a deep path: the compiler command line exceeds the Windows limit. Build from a short path to fix it.
- Current build size: RAM 7 %, flash 10 %.

## Console commands

Use the USB-C port with any serial terminal.

| Command | Action |
|---|---|
| `status` | calibration state, axes, live deceleration, VIN, brake wire, lamp current, faults |
| `stream on` / `stream off` | 10 Hz CSV for logging rides: `ms,fx,fy,fz,decel,bias,lamp,cal,brk_v,vin_v,lamp_a` |
| `cal reset` | forget the mounting and learn it again |
| `fwd +x` … `fwd -z` | set the forward axis by hand, if you know how the board is mounted |
| `set on 1.3`, `set off 0.7`, `set maxon 15` | thresholds (persist) |
| `enable` / `disable` | engine-brake detection on or off (persists) |
| `test 2` | drive the lamp for 2 s (needs 12 V) |
| `clearfault`, `defaults`, `factory`, `reboot` | |

## First ride

1. Power the bike and leave it still for about 2 s. "Up" is learned.
2. Ride and brake normally with the lever or pedal a few times, at least 3 firm stops in a straight line.
3. `status` should then say `calibration: ready`. From that point, engine braking lights the lamp.

## Host simulation tests

The detector is tested against synthetic rides. The simulation includes:
- a random sensor orientation;
- LIS2DH12 offset, noise and quantisation;
- engine vibration and potholes;
- slopes, crests and leaned corners;
- rider braking, gear shifts, coasting and acceleration.

```
cd test_host
c++ -std=c++17 -O2 -I../lib/brake_detector sim_test.cpp ../lib/brake_detector/brake_detector.cpp -o sim_test && ./sim_test
```

`zig c++` or `g++` both work.

Current results:

| Test | Result |
|---|---|
| 40 random mountings, including flat, vertical and upside-down | all calibrate; forward axis within 4.1°; no missed events; worst onset 0.45 s; worst release 0.96 s |
| Downhill entry, hill crest, 45° lean, upshifts, rough road, gentle coast | lamp stays dark |
| Engine braking at 1.6 to 3 m/s², on an 8 % downhill, mid-corner, on a rough road | lamp lights within 0.45 s |
| Remount | the new mounting is re-learned to within 1.5° |
| Before calibration | the lamp is never driven |

## Known limitations

- **No speed sensor.**
  - A sudden and sustained steep downhill entered quickly can look like deceleration. The onset gate and 15 s timeout limit the effect.
  - A uphill can hide mild engine braking. This fails safe: the lamp stays dark.
- **Thresholds are deceleration-based.**
  - Light engine braking in top gear may stay below 1.3 m/s² and will not light the lamp. That is by design, and matches R13-H.
  - Lower `set on` if you want more sensitivity.
- **Not yet tested on a real motorcycle.**
  - Log a few rides with `stream on` and check the decel trace before trusting it.
- **Hardware to verify on the bench: GPIO40 (`LAMP_EN`) at reset.**
  - The ESP32-S3 TRM describes GPIO40 (MTDO) as having no pull at reset.
  - Some users report it going high briefly after reset, apparently tied to the USB-OTG download mode.
  - With R27 at 100 k, check `LAMP_EN` on a scope at power-up.
  - If it glitches, either burn `EFUSE_DIS_USB_OTG_DOWNLOAD_MODE`, or move `LAMP_EN` to a GPIO with a defined reset state in a future revision.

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
- **LIS2DH12 register map:** ST datasheet (LCSC C110926)
- **GPIO40 reset behaviour:** [esp32.com thread](https://esp32.com/viewtopic.php?p=112047)
