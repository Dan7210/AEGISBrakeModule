# AEGIS rev 2: lowering the JLCPCB assembled-board cost

*Prepared 2026-12-27. Part data comes from JLCPCB's part pages and parts API on that date. Stock and prices change daily, so re-check them before ordering.*

> **Update: implemented as rev 3** on branch `rev3-economic-assembly`, with U2 → ESP32-C3-WROOM-02-N4 and U8 → MMA8452QR1. One correction to the summary below: J2's page does say "Economic and Standard", but it also rates the USB4105 "Assembly Difficulty: High" and adds a special-part fee. That is the likely reason JLC flagged it. Rev 3 therefore also swaps J2 for the HRO TYPE-C-31-M-12 (`C165948`), which has neither. See `DESIGN_REVIEW_JLCPCB.md` §R3.

## Summary

- **Why the order is Standard.** Two parts force Standard assembly: **U2, the ESP32-S3-MINI-1**, and **U8, the LIS2DH12**. Both have their solder pads hidden under the body, and JLC marks both "Standard Only". Every other part, including J2 (the USB-C connector), is marked "Economic and Standard" on JLC's own part page.
- **Economic is reachable** by swapping two parts:
  - U2 → **ESP32-C3-WROOM-02-N4** (C2934560)
  - U8 → **MMA8452QR1** (C11360)

  Both are Economic-capable and in stock. Every other part stays as it is.
- **Estimated saving: about $45 per order.** I estimate about **$129 for 5 boards** on Economic, against your **$174.82** Standard quote. That's $25.80 per board instead of $35.
  - The saving is mostly JLC's fixed per-order fees (setup, stencil), so it shrinks per board as quantity grows.
  - It is an estimate from my cost model, not a JLC quote. My model predicted $129 for the current design on Economic too; the true Standard premium is whatever your quote shows above that.
- **The swap is a real redesign, not a part substitution:**
  - schematic changes and a re-layout of the MCU and accelerometer area;
  - a new pin map;
  - a firmware port to a different chip and a different accelerometer;
  - a fresh round of checks.
- **The MMA8452Q is end-of-life** at NXP. It suits a few small runs from current stock (2,799 at JLC), but not a design you plan to keep building.
- **The long-term Economic choice is NXP's FXLS8974CF** (C5190708), the recommended replacement. It is Economic-capable, but **out of stock at JLC today**.
- **My recommendation:**
  - **One run of 5 boards:** order as-is on Standard. The redesign's cost and risk outweigh a one-time ~$45 saving.
  - **Repeated runs, or 10+ boards per order:** do the redesign with the ESP32-C3-WROOM-02. Use the FXLS8974CF if it is back in stock when you redesign, otherwise the MMA8452Q.

## 1. What forces Standard assembly

JLC's part pages have a **"PCBA Type"** field. I checked it for every line of the BOM:

| Ref | Part | LCSC | PCBA Type | X-ray flag | MSL |
|---|---|---|---|---|---|
| **U2** | ESP32-S3-MINI-1-N8 | C2913206 | **Standard Only** | yes | 3 |
| **U8** | LIS2DH12TR (LGA-12 2×2) | C110926 | **Standard Only** | yes | 3 |
| J2 | GCT USB4105-GF-A | C3020560 | Economic and Standard | no | 1 |
| *all 28 other lines* | | | Economic and Standard | no | |

- **U2 and U8** are land-grid packages: their pads are underneath, so JLC needs X-ray inspection to check the joints. That service is Standard only.
- **J2 is not a blocker** according to JLC's data. If JLC's order page still flags it after U2 and U8 are swapped, it would be for a board-specific reason, such as the connector overhanging the board edge. Ask JLC support, or look at an all-SMD USB-C connector then. I could not reproduce the J2 flag from the part data.

## 2. Option A: keep the design, order Standard

This is the current state: **$174.82 for 5 boards**, about $35 each. Some ways to trim it without changing the design:

| Lever | Effect | Notes |
|---|---|---|
| Order **2** boards instead of 5 | Lower total, higher cost per board | Fees are per order, so 2 boards still carry the full setup cost |
| Order **more** boards | Cost per board falls quickly | The fixed fees are spread out. In my Economic model: 10 boards ≈ $18 each, 30 ≈ $13 each; Standard will be a few dollars more per board |
| Hand-solder **J5/J6** | Saves JLC's hand-soldering charge for 2 THT parts | Easy 5 mm-pitch terminals. Only worth it if the line item is noticeable |
| HASL (with lead) finish, green mask | Avoids surface-finish and colour surcharges | Probably already chosen |
| JLC coupons | Often a few dollars off PCBA | Check the account's coupon centre before paying |
| Cheapest shipping | Varies, roughly $10–25 | Global Standard Direct Line is usually cheapest |

**Extended parts** cost about $3 each per order on both Economic and Standard. The board has 14, so about **$43 per order**. They are almost all ICs chosen for a specific function:
- ideal-diode controller, dual MOSFET, buck converter, high-side lamp driver;
- power mux, LDO, ESD array, ESP32 module, accelerometer;
- fuse, inductor, TVS diodes, USB-C connector.

JLC's basic library holds mainly passives and very common parts. My searches found **no confirmed basic-library equivalent** for any of these. The only possible candidates are D3/D4 (TVS) and F1 (fuse), worth about $3–6. I wouldn't change safety parts just for that.

## 3. Option B: redesign for Economic assembly

### 3.1 Replacement candidates checked

**WiFi/MCU modules** (replacing U2, the ESP32-S3-MINI-1-N8):

| Part | LCSC | PCBA Type | Stock | Price, 1 / 10 | Notes |
|---|---|---|---|---|---|
| ESP32-S3-MINI-1-N8 *(current)* | C2913206 | Standard Only | 13,201 | $4.70 / $4.13 | LGA module |
| ESP32-S3-WROOM-1-N8 | C2913198 | **Standard Only** | 4,212 | $4.38 / $3.91 | No X-ray flag, but still Standard only |
| ESP32-C3-MINI-1-N4 | C2838502 | Standard Only | — | — | LGA module |
| **ESP32-C3-WROOM-02-N4** | **C2934560** | **Economic and Standard** | 15,959 | **$3.04 / $2.65** | 18 × 20 mm, castellated edge pads. Native USB. **Cheaper than the current module** |

**Accelerometers** (replacing U8, the LIS2DH12):

| Part | LCSC | Package | PCBA Type | Stock | Price, 1 / 10 | Notes |
|---|---|---|---|---|---|---|
| LIS2DH12TR *(current)* | C110926 | LGA-12 2×2 | Standard Only | 4,374 | $1.13 / $1.00 | |
| **MMA8452QR1** (NXP) | **C11360** | QFN-16 3×3 | **Economic and Standard** | 2,799 | **$2.82 / $2.41** | 12-bit, ±2/4/8 g, I²C, 32-sample FIFO, up to 800 Hz. **End of life** at NXP |
| MMA8452QT (NXP) | C122560 | QFN-16 3×3 | Economic and Standard | — | — | Tray variant of the same EOL part |
| **FXLS8974CFR3** (NXP) | **C5190708** | DFN-10 2×2, wettable flanks | **Economic and Standard** | **0** | $3.63 / $3.55 | NXP's recommended successor. **Active part, but out of stock at JLC** |
| FXLS8962AFR1 (NXP) | C5190738 | DFN-10 2×2 | Economic and Standard | 0 | $3.11 / $2.66 | Out of stock |
| FXLS8964AFR3 (NXP) | C5190703 | DFN-10 2×2 | Economic and Standard | 0 | $12.53 | Out of stock, expensive |
| MPU-6050 (TDK) | C24112 | QFN-24 4×4 | Economic and Standard | 5,383 | $22.17 / $19.81 | 6-axis. EOL per TDK, and far too expensive |
| MPU-6500 (TDK) | C50278 | QFN-24 3×3 | Standard Only | 8,977 | $4.60 | |
| MXC6655XA (MEMSIC) | C5189050 | LGA-12 2×2 | Standard Only | 4,213 | $0.66 | |
| ADXL367 (ADI) | C17643415 | LGA-12 | Standard Only | 0 | $12.16 | |
| ADXL327 (ADI, analog) | C208594 | LFCSP-16 4×4 | Economic and Standard | 3 | $10.77 | Analog output, 3 in stock. Not viable |

Most small accelerometers are LGA, and every LGA one is Standard-only. The Economic-capable ones are QFN or DFN parts whose terminals are visible at the package edge.

### 3.2 Estimated cost

My cost model uses JLC's published Economic fees (setup, stencil, $3.07 per extended part, per-joint charges) and live part prices. The only change is U2/U8 swapped to C2934560/C11360:

| Boards | Current design, **Standard** (your quote) | Redesign, **Economic** (estimate) | Saving |
|---|---|---|---|
| 5 | **$174.82** ($34.96 each) | **≈ $129** (≈ $25.82 each) | ≈ $46 per order |
| 2 | — | ≈ $92 (≈ $46 each) | |
| 10 | — | ≈ $179 (≈ $17.86 each) | |
| 30 | — | ≈ $395 (≈ $13.16 each) | |

The parts cost barely changes: the ESP32-C3 module is about $1.66 cheaper, and the MMA8452Q about $1.69 dearer. The saving is the Economic fee structure.

### 3.3 What the redesign involves

**Hardware**
- **Module footprint and layout.**
  - The WROOM-02 is 18 × 20 mm with castellated pads; the MINI-1 is 15.4 × 20.5 mm.
  - The module area at the right edge needs re-placing and re-routing. The antenna must stay at the board edge with its copper keep-out.
  - The front logo, which sits next to U2, may need to move.
- **Pin map.** The ESP32-C3 has fewer GPIOs, but enough for this board. A workable assignment:

  | Function | ESP32-C3 pin | Notes |
  |---|---|---|
  | VIN_SNS (ADC) | GPIO0 | ADC1 channel 0 |
  | BRK_SNS (ADC) | GPIO1 | ADC1 channel 1 |
  | LAMP_ISNS (ADC) | GPIO3 | ADC1 channel 3 (GPIO2 avoided, see below) |
  | PWR_ST | GPIO4 | |
  | I²C SDA / SCL | GPIO5 / GPIO6 | Keep the 4.7 k pull-ups |
  | ACC INT1 | GPIO7 | INT2 dropped; the firmware doesn't use it |
  | HSS_SEN | GPIO8 | Strapping pin. Add a 10 k pull-up. A high SEn at boot only enables current sense, which is harmless |
  | **LAMP_EN** | **GPIO10** | Not a strapping or JTAG pin. Keep the 100 k pull-down |
  | BOOT button | GPIO9 | Strapping pin; same role as IO0 today |
  | USB D− / D+ | GPIO18 / GPIO19 | Native USB-Serial/JTAG, so flashing over USB-C still works |
  | UART TX / RX test points | GPIO21 / GPIO20 | |
  | spare | GPIO2 | Strapping pin. Pull it up and leave it unused |

  Verify the strapping-pin requirements (GPIO2, GPIO8, GPIO9) against the ESP32-C3-WROOM-02 datasheet during the redesign. Putting LAMP_EN on a plain GPIO also removes the GPIO40 reset-glitch question from the firmware README.
- **ADC range.** The ESP32-C3 ADC reads up to about 2.5 V at 11 dB attenuation; the S3 reads about 3.1 V.
  - The ×11 dividers still fit: 16.5 V reads as 1.5 V.
  - The lamp-current sense saturates sooner. At R28 = 1 kΩ, 2.4 V corresponds to about 1.1 A, which is still above any LED brake lamp. Keep R28 and lower the firmware fault threshold to about 2.4 V, or drop R28 to 750 Ω for more headroom.
- **Accelerometer footprint.**
  - The MMA8452Q is QFN-16 3×3 at I²C address 0x1C/0x1D, with INT1/INT2.
  - The FXLS8974CF is DFN-10 2×2, a different footprint. **Choose one before laying out.** They are not drop-in for each other.

**Firmware**
- **Build target.** PlatformIO environment changes to an ESP32-C3 board, still with USB CDC on boot. Update the pin constants in `board.h`.
- **New accelerometer driver.** The LIS2DH12 driver is replaced with an MMA8452Q (or FXLS8974CF) driver: 12-bit, ±8 g, 400 Hz, FIFO with a watermark interrupt. The rest of the firmware only sees m/s² samples, so this is contained.
- **Unchanged.** The detector library (`lib/brake_detector`) and the host simulation tests need no changes. They don't depend on the chip.
- **Safety thresholds.** Re-tune the ADC thresholds for the C3's input range.

**Checks again:** ERC/DRC, the CPL rotation check against JLC's models, a new cost check, and a host-test run.

**Risk.** A new MCU and a new sensor on an unbuilt board add new ways for the first prototypes to fail. The current S3 design hasn't been built yet either, so neither version is proven. The redesign does add work before the first boards arrive.

## 4. Option C: Economic with the FXLS8974CF

This is the same as Option B, but with NXP's active FXLS8974CF in place of the end-of-life MMA8452Q:
- It is the right part if this board will be built repeatedly.
- It has 0 stock at JLC today.
- Two ways to get it:
  1. **Wait** for JLC/LCSC to restock (check C5190708).
  2. Use **JLC Global Sourcing / parts pre-order**, which buys from distributors such as Mouser or Digi-Key and holds the parts for your order. This adds lead time and a sourcing fee, so it only pays off for larger or repeated orders.

## 5. Comparison

| | A: as-is, Standard | B: C3-WROOM-02 + MMA8452Q, Economic | C: C3-WROOM-02 + FXLS8974CF, Economic |
|---|---|---|---|
| 5 boards | $174.82 (quote) | ≈ $129 (estimate) | ≈ $133 (estimate; +$0.80 per board for the sensor), once stock exists |
| Redesign | none | MCU area re-layout, new pin map, firmware port and new driver | same as B |
| Order now? | yes | yes, after the redesign | no, accelerometer out of stock |
| Part lifecycle | all active | accelerometer EOL | all active |
| Side benefits | X-ray-inspected module joints | cheaper module; LAMP_EN moves to a glitch-free pin | same as B |

**Bottom line:**
- **Single 5-board run:** go with **A**.
- **More runs ahead:** do the **B/C redesign**, choosing the accelerometer by stock at that time. The ESP32-C3-WROOM-02 part of the change is worthwhile on its own if a redesign happens for any reason.

## Sources

- **JLCPCB part pages** (PCBA Type, stock and price, read 2026-12-27):
  - U2 and U8 today: [C2913206](https://jlcpcb.com/partdetail/C2913206), [C110926](https://jlcpcb.com/partdetail/C110926)
  - J2: [C3020560](https://jlcpcb.com/partdetail/C3020560)
  - Module candidates: [C2913198](https://lcsc.com/product-detail/WiFi-Modules_Espressif-Systems-ESP32-S3-WROOM-1-N8_C2913198.html), [C2934560](https://jlcpcb.com/partdetail/3281215-ESP32_C3_WROOM_02N4/C2934560), [C2838502](https://jlcpcb.com/partdetail/EspressifSystems-ESP32_C3_MINI_1N4/C2838502)
  - Accelerometer candidates: [C11360](https://www.lcsc.com/product-detail/C11360.html), [C122560](https://jlcpcb.com/partdetail/NXPSemicon-MMA8452QT/C122560), [C5190708](https://lcsc.com/product-detail/Accelerometers_NXP-Semicon-FXLS8974CFR3_C5190708.html), [C5190738](https://jlcpcb.com/partdetail/NXPSemicon-FXLS8962AFR1/C5190738), [C5190703](https://jlcpcb.com/partdetail/NXPSemicon-FXLS8964AFR3/C5190703), [C24112](https://jlcpcb.com/partdetail/TDKInvenSense-MPU6050/C24112), [C50278](https://jlcpcb.com/partdetail/C50278), [C5189050](https://jlcpcb.com/partdetail/MEMSIC-/C5189050), [C17643415](https://jlcpcb.com/partdetail/ADXL367BCCZ-RL7/C17643415), [C208594](https://jlcpcb.com/partdetail/ADXL327BCPZ/C208594)
- **JLCPCB assembly rules:**
  - [PCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)
  - [Prototype assembly: Economic vs Standard](https://jlcpcb.com/solutions/pcb-prototype-assembly)
  - [What the assembly price includes](https://jlcpcb.com/help/article/pcb-assembly-price)
- **"Standard only" parts and setup fees:**
  - [TechOverflow: known Standard-only parts](https://techoverflow.net/2024/04/10/jlcpcb-pcb-assembly-list-of-known-standard-only-parts/)
  - [z2amiller: JLCPCB PCBA notes](https://z2amiller.github.io/pedalfx/docs/JLCPCBA.html)
- **MMA8452Q end of life and NXP's recommended replacements:**
  - [NXP MMA8452Q (no longer manufactured)](https://nxp.com/products/no-longer-manufactured/2g-4g-8g-low-g-12-bit-digital-accelerometer:MMA8452Q)
  - [NXP community: MMA8452Q alternative](https://community.nxp.com/t5/Sensors/3-axis-12-bit-accelerometer-MMA8452Q-Alternative/m-p/1211768)
- **FXLS8974CF:** [NXP product page](https://nxp.com/products/FXLS8974CF)
- **MPU-6050 lifecycle:** [TDK InvenSense](https://invensense.tdk.com/?p=559)
- **Searches for basic-library alternatives** (no confirmed basic parts found):
  - [JLC SMBJ24A listing](https://jlcpcb.com/partdetail/hongjiacheng-SMBJ24A/C19077578)
  - [JLC USBLC6-2SC6 alternative listing](https://jlcpcb.com/partdetail/USBLC6-2SC6/C2827654)
