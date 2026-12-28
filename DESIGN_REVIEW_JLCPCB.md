# AEGIS / MotorcycleBLC — Design Review and JLCPCB Assembly Prep

Review date: 2026-12-27 · Revision reviewed: git `480b928` (PCB rev 1.1, gerbers in `MotorcycleBLC/Gerbers/AEGIS-Rev1-1.zip`)

> **Status: resolved in rev 2, cost-reduced in rev 3 and rev 4.** Section R4 describes the rev 4 cost and size reduction. Section R3 describes the rev 3 changes for Economic assembly. Section 0 describes the rev 2 redesign. Sections 1–7 are the original rev 1.1 review, kept as the record.

## R4. Rev 4 — lower cost, smaller board (2026-12-28, branch `rev4-cost-size`)

`REV4_PROPOSAL.md` has the reasoning and the approved decisions. JLC quoted rev 3 at $120.41 for 5 boards: $61.62 of parts, plus $40.17 for 15 Extended part numbers and $3.97 for hand-soldering the terminal blocks. Rev 4 goes after all three.

**Circuit changes.**

| Change | Parts | Why |
|---|---|---|
| Ideal-diode + overvoltage cutoff removed | U3 LM74502, Q1 AO4882, R1, R2, C4, R16 | 2 Extended parts. Replaced by D5 |
| **D5 SS54 in series with the whole 12 V rail** (VIN_F → +12V) | `C22452`, Basic, 5 A / 40 V, SMA | Blocks reverse battery for everything, and stops the brake wire back-feeding the 12 V input through the VN7140's output body diode when the rider brakes. VCC of the VN7140 and the buck both sit behind it |
| USB power path simplified | U6 TLV758, U7 TPS2116, R11, R12, R14, R15, R26, C9 removed; **D7 B5819W** `C8598` (Basic) feeds VBUS into the 12 V rail | The buck runs from 4 V, so USB alone makes 3.3 V for bench work. D5 keeps VBUS out of the bike wiring |
| USB ESD array removed | U5 USBLC6 | USB is a lid-off service port |
| Terminal blocks → solder pads | J5, J6 → **J1**, 3 pads (+12V, GND, BRAKE), 4.8 mm pitch | No through-hole parts, no hand-soldering fee, one less Extended part, and no 11.6 mm tall part |
| Fixed buck → adjustable | U4 TPS560430**X3F** → TPS560430**X** `C524782`, R34 47k / R35 20k | $0.40 instead of $1.38. VOUT = 1.00 V × (1 + 47/20) = 3.35 V |
| Accelerometer | U8 MMA8452QR1 (end of life) → NXP **MMA8451QR1** `C118083`; C22 BYP capacitor kept | Same QFN-16 land pattern and pinout, Economic, and not X-rayed. Built first with the Tokmas LIS2DH12TR `C55263869`, but JLC's quote added $8.25 of X-ray inspection for its LGA package (see Cost) |
| 0805 → 0603 | All resistors, the 100 nF and 1 µF capacitors | All Basic. 10 µF / 22 µF stay 0805 (1206 for 50 V) to keep their capacitance under bias |
| VIN_SNS moved | IO0 → IO4 (PWR_ST is gone); now measured on +12V, after D5 | Reads about 0.4 V below the battery; on USB alone it reads about 4.6 V, which the firmware treats as "no bike supply" |

Unchanged: F1 2 A fuse, D3/D4 SMBJ20CA, the VN7140AS lamp driver with its MultiSense and GND network (R5 100 Ω), the brake-wire and supply dividers, the buttons, the LEDs and the ESP32-C3-WROOM-02.

**Failure modes accepted with this change** (discussed before approval):
- No overvoltage cutoff. Every part on the 12 V rail is rated to at least 36 V, and the TVS clamps transients at 32.4 V. Above about 22 V sustained, the TVS conducts until F1 blows, which is fail-safe.
- D5 drops about 0.4 V and dissipates up to about 0.5 W at 1 A of lamp current. That is within the SMA package rating, and it sits on 1.2–1.5 mm power traces.
- With D5 blocking the whole rail, reverse battery puts no current through the VN7140's GND network, so R5 is safe without its own diode.

**Pin map (ESP32-C3).** As rev 3, except: supply ADC `VIN_SNS` is IO4 (ADC1_CH4), PWR_ST is gone, and IO0 is spare.

**Layout.**
- **Board:** 52 × 38 mm (rev 3: 77 × 62), R2 corners, two M2 holes. The ESP32 antenna is at the right-hand edge with a copper keep-out on both layers. All parts are on the top side.
- **Power routing:** the 12 V and lamp paths are hand-routed and locked (`tools/pcbgen/route_power.py`). J1 → F1 → D5 → +12V bus → VN7140 VCC loop; the VN7140 output goes through two vias inside that loop to B.Cu, then to J1.3. Everything else is autorouted (Freerouting), then GND is poured on both layers and stitched.
- **Silkscreen:** front only. Reference designators are on the fab layer; the silkscreen has the harness labels (+12V, GND, BRAKE), BOOT/RESET, the PWR and LAMP LEDs, the RX/TX/GND/3V3 test pads, the logo and "rev 4.0".
- **Board geometry:** the outline, keep-out, logo position and pour all come from `tools/pcbgen/design.py`.
- **Light pipes:** D1 and D2 are 6 mm apart, so the enclosure's light pipes fit.

**JLC files.** 25 BOM lines and 53 placements. 8 Extended parts: U1, U2, U4, U8, J2, L1, F1 and D3/D4. Every rotation was matched against JLC's own footprint for that LCSC part:
- **D5 (SS54):** JLC's footprint numbers the pads the other way round from KiCad's (JLC: pad 1 = anode). `jlc.py` swaps them, the same way it does for the LEDs.
- **U8:** JLC's footprint for the MMA8451Q is its FXOS8700CQ QFN-16 3×3 land pattern: same pad numbering, rotation 0, centroid offset 0.

**Verification.**
- ERC: 0 violations.
- DRC (all severities, with schematic parity): 0 violations, 0 unconnected, 0 parity issues.
- Firmware builds with no warnings, and the host simulation passes.
- Enclosure rebuilt in SolidWorks: 0 interferences.

**Firmware.** New driver `firmware/lib/mma8451q`: the rev 3 MMA8452Q driver, extended for the MMA8451Q's FIFO.
- **Detection:** WHO_AM_I 0x1A, I2C 0x1C with SA0 low.
- **Setup:** 200 Hz, ±8 g at 1024 LSB/g (14-bit), high-resolution oversampling.
- **Sampling:** the 32-sample FIFO (circular mode) raises its watermark interrupt every 4 samples on INT1, push-pull active-high. The task drains it into a 64-sample ring; an F_OVF flag counts as dropped samples.
- **USB-only power** is now detected from VIN_SNS (below 6 V), not PWR_ST.

**Cost.** JLC quoted the Tokmas build at **$79.79 for 5 boards**: $32.22 parts, $24.72 for 8 Extended parts ($3.09 each), $8.25 X-ray inspection for the LGA-12, plus setup, stencil, SMT, placement confirmation and nitrogen. Rev 3 was quoted $120.41.
- `tools/pcbgen/cost.py` now uses these fees and charges X-ray per LGA/BGA part fitted (JLC's tiers: $1.64 each for 1–10, $0.82 for 11–50). Run on the quoted BOM it gives $81.29, $1.50 high, because JLC's part prices have dropped since it fetched them.
- With the MMA8451Q: about **$80.84 for 5** ($16.17 each), $56.47 for 2 and $113.80 for 10. At 5 boards that is only about $0.45 less than the Tokmas build: the MMA8451Q costs $2.38 against $0.84, which cancels most of the $8.20 X-ray saving. At 10 or more boards the Tokmas part would be cheaper.

**Open risks.**
- **Accelerometer FIFO:** the driver's FIFO handling is new (rev 3 read one sample per interrupt). Check on the first boards that `status` shows WHO_AM_I 0x1A and no dropped samples.
- **No USB ESD protection:** plug USB in with the lid off and the bike off.


## R3. Rev 3 — redesign for JLC Economic assembly (2026-12-27, branch `rev3-economic-assembly`)

Rev 2 needed JLC's Standard assembly ($174.82 quoted for 5). Rev 3 swaps the three parts responsible, so Economic should be accepted. `COST_REDUCTION_REPORT.md` has the background. The circuit, protection and lamp path are otherwise unchanged.

| Ref | Rev 2 | Rev 3 | Why |
|---|---|---|---|
| U2 | ESP32-S3-MINI-1-N8 `C2913206` (Standard only, X-ray) | **ESP32-C3-WROOM-02-N4** `C2934560` | Castellated module, "Economic and Standard". KiCad library symbol and footprint |
| U8 | LIS2DH12TR `C110926` (LGA, Standard only, X-ray) | **MMA8452QR1** `C11360` | QFN-16 3×3, "Economic and Standard". NXP lists it as end-of-life: about 2,800 in stock at JLC |
| J2 | GCT USB4105-GF-A `C3020560` | **HRO TYPE-C-31-M-12** `C165948` | JLC rates the USB4105 "Assembly Difficulty: High" and charges a special-part fee. The HRO part has neither, is common at JLC (174k in stock) and has a KiCad footprint. Same pinout and position |

**New parts.** C22 (100 nF, MMA8452Q BYP pin). R32 and R33 (10 k pull-ups on the IO8 and IO2 strapping pins).

**Pin map (ESP32-C3).**

| Function | Pin | Function | Pin |
|---|---|---|---|
| Supply ADC `VIN_SNS` | IO0 | I2C SDA / SCL | IO5 / IO6 |
| Brake-wire ADC `BRK_SNS` | IO1 | Accel INT1 (data ready) | IO7 |
| Lamp current ADC `LAMP_ISNS` | IO3 | MultiSense enable `HSS_SEN` (R32 pull-up) | IO8 |
| Mux status `PWR_ST` | IO4 | BOOT button (SW1) | IO9 |
| Lamp enable `LAMP_EN` | IO10 | USB D− / D+ | IO18 / IO19 |
| UART RX / TX (test pads) | IO20 / IO21 | Spare (R33 pull-up) | IO2 |

- `LAMP_EN` moved from the S3's GPIO40 to IO10, which has no strapping role. That removes the rev 2 open question about a power-up glitch.
- All three analog inputs are on ADC1.
- The C3 ADC reads up to about 2.5 V at 11 dB:
  - The 100 k / 10 k dividers still cover 27 V.
  - The MultiSense fault threshold moves to 2.4 V, which is about 1.1 A of lamp current. That's still well above an LED brake lamp.

**Layout.**
- The module sits where the S3 did, with its antenna at the right-hand edge. The copper keep-out under the antenna is redrawn for the new module.
- The decoupling, the EN RC and the IO8 pull-up sit along its top row of pins. The ADC filters and the IO2 pull-up sit along the bottom row.
- The board was re-placed, autorouted and poured from scratch.
- Outline, holes, connectors, logo and silkscreen labels are unchanged.
- The obsolete USB4105 DRC rule was removed.

**Verification.**
- ERC: 0 violations.
- DRC (all severities, with schematic parity): 0 violations, 0 unconnected, 0 parity issues.
- JLC files: 31 BOM lines, 67 placements. Every rotation was checked against JLC's own footprint; U2, U8 and J2 match exactly.
- Every BOM part's JLC page read "PCBA Type: Economic and Standard" on 2026-12-27.
- Firmware builds for the ESP32-C3, and the host simulation passes at the new 200 Hz sample rate.

**Cost.** About $120 for 5 boards on Economic: an estimate from live JLC prices, before shipping. Rev 2 was quoted $174.82 on Standard.

**Open risk.** JLC also rates the ESP32-C3-WROOM-02-N4 "Assembly Difficulty: High", though it has no special fee and is listed as Economic. A September 2025 build write-up reports it assembled on Economic. If JLC's quote still forces Standard, the order page names the part responsible.

## 0. Rev 2 — what was changed (2026-12-27)

All findings below were addressed by a full redesign: a new schematic, a new layout, and new libraries. The board outline (77 × 62 mm), the four M3 holes, and the J5/J2 positions are unchanged, so the existing case still fits. The original findings (Sections 1–7) are kept as the record of *why* each change was made.

**Verification of the committed rev 2 files:** ERC 0 violations · DRC 0 violations · 0 unconnected · 0 schematic-parity issues. Every placed part has an LCSC number, and JLC has every one in stock in at least 5× the quantity for a 2-board order. Tightest: USB4105 at 960 and SMBJ20CA at 3,828; checked live on 2026-12-27.

### 0.1 Wiring and safety model

J5 and J6 are two 2-way DEGSON DG301 blocks. They interlock end-to-end into one 4-way block at the same 5.0 mm pitch and the same position as the old 4-way J5, so the case still fits.

| Terminal | Net | Connect to |
|---|---|---|
| J5.1 | VIN_RAW | Switched +12 V (live with ignition) |
| J5.2, J6.2 | GND | Ground / battery − |
| J6.1 | BRAKE | The bike's brake-lamp wire (the same wire the brake switch drives) |

AEGIS **adds** current to the brake-lamp wire. It never breaks the bike's own brake circuit. If the board fails open, the brake light still works normally from the brake switch. A failed-short output is prevented by the protected high-side switch (below), and the 2 A fuse covers anything worse.

### 0.2 Circuit changes

| Block | Rev 1.1 | Rev 2 | Why |
|---|---|---|---|
| Input fuse | 3 A PTC 0603 | **F1 0466002.NRHF 2 A fast, 63 V, 1206** (C3105) | Stocked; sized for LED lamps plus logic |
| Surge TVS | TVS1400 unidirectional | **D3 SMBJ20CA bidirectional** (C8832), after the fuse | Survives reverse battery. 22.2 V min breakdown sits above the OV trip; clamps ≤ 32.4 V |
| Reverse/OV | LTC4365 (≈14 pcs at LCSC) + Si7216DN (not at LCSC) | **U3 LM74502DDFR + Q1 AO4882** back-to-back 40 V N-FETs | In stock. OV trip = 1.25 V × (200k+15k)/15k ≈ **17.9 V** (16.7–19.1 V) |
| R16 bypass | "DNC" 0 Ω | **R16 marked DNP** (`dnp yes`, excluded from the CPL) | As requested. Never fit it on a vehicle |
| Buck | TPS560430**X3F** + 51k/22.1k divider (would give ≈ 10.9 V) | Same IC, **FB tied straight to the output**, divider removed | X3F is the fixed 3.3 V part |
| Buck inductor | ASPI-6045S (out of stock) | **L1 SWPA4020S120MT 12 µH** (C96886) | Stocked; 4 × 4 mm |
| Lamp switch | BV1HJ180 (not at LCSC) | **U1 ST VN7140ASTR** automotive high-side driver (C443994), 140 mΩ | 12 A current limit, power/thermal limiting, rated for LED rear-lamp loads. MultiSense current feedback goes to IO10 (R28 1k / R29 10k / C21). 10 k protection resistors on INPUT/SEn (R31, R30). R5 100 Ω ground network (ST rule: ≤ 0.6 V / IS(on) 5 mA). R27 100k holds the lamp off during boot. *The BSP762T I first chose sold out at both JLC and LCSC (2 left) while I was working* |
| Lamp TVS | none | **D4 SMBJ20CA** on BRAKE | Inductive kicks and dump transients on the shared wire |
| Accelerometer | MC3419 (0–2 in stock) | **U8 LIS2DH12TR** (C110926), I²C 0x18, INT1/INT2 wired | Stocked, cheap, well supported |
| New sensing | — | BRAKE and +12V dividers (100k/10k + 100 nF) to ADC | Firmware can see when the rider is braking and detect charging faults |
| Power mux | TPS2116 | Same; ST to IO8 | Firmware can tell USB power from bike power |
| GPIO0 cap | C10 on IO0 | Removed | Interfered with boot strapping |
| Terminal | Phoenix 1988820 (3.5 mm), later DG301-5.0-04P | **J5 + J6: 2× DG301-5.0-02P** (C5371917) | The 4-pole DG301 shows 0 in stock at JLC and LCSC. The interlocking 2-poles are stocked and use identical pads |

**Firmware impact:**
- IO40: lamp enable (active high).
- IO9: lamp-sense enable (SEn).
- IO10: lamp current ADC. I_lamp ≈ V × 470 / 1 kΩ, with K ≈ 470 (±15–25 %). A saturated reading (> 3 V) means a fault: short, overload or overtemperature.
- IO4: brake-wire ADC (V_wire = V_adc × 11).
- IO5: supply ADC (× 11).
- IO6 / IO7: LIS2DH12 INT1 / INT2.
- IO8: mux status (low = running from USB).
- IO17 / IO18: SDA / SCL.
- IO19 / IO20: native USB.
- The old MC3419 driver must be replaced with a LIS2DH12 driver.

### 0.3 Layout changes

- The lamp-current path is hand-routed and locked:
  - J5.1 → F1 → Q1 → +12V trunk → U1 (VCC pins 5 and 8) → BRAKE → J6.1.
  - Width is 1.2–1.5 mm; it narrows only at the IC pins.
  - U1's outputs sit between its VCC pins, so BRAKE drops through 3 vias (0.8/0.4 mm) to a 1.5 mm bottom-layer trace.
- All other routing is autorouted (Freerouting 2.6), followed by GND pours on both layers and ≈240 stitching vias.
- ESP32-S3-MINI-1: the antenna sits at the board edge, with a copper keep-out on both layers.
- Silkscreen:
  - J5/J6 pin labels on the back.
  - One outline drawn around the stacked terminal pair.
  - Labelled test pads: VIN_F, +12V, +3V3B, +3V3U, +3.3V, GND, TXD0, RXD0, BRAKE.
  - Passive reference designators are on the fab layer, which keeps the silk legible.
  - The A.E.G.I.S. logo (traced from `Logo.png`, 15.0 × 16.5 mm) sits on the front silkscreen, in the open area between U1 and U2. The back keeps only the wiring labels. It is the `AEGIS:AEGIS_Logo` footprint, excluded from the BOM and placement files.
- New project libraries: `AEGIS.kicad_sym`, `AEGIS.pretty`, `AEGIS.3dshapes`. The old `1_Library.kicad_sym` is no longer used.

### 0.4 JLCPCB files (`MotorcycleBLC/jlcpcb/`)

- `AEGIS_rev2_gerbers.zip`: gerbers plus PTH/NPTH drill.
- `AEGIS_BOM_JLCPCB.csv`: 31 lines.
- `AEGIS_CPL_JLCPCB.csv`: 64 placements.

CPL rotations and offsets were computed per part by matching the KiCad pads to JLC's own EasyEDA footprint for the same LCSC number. For LEDs the match is by anode/cathode. Every match has a residual under 0.25 mm. **Still check JLC's placement preview**, especially U1, U3, U4, U5, U7, Q1, J2, J5/J6 and the LEDs D1/D2. The fixed rotation corrections are listed in the table below.

| Ref | KiCad rot | CPL rot | Ref | KiCad rot | CPL rot |
|---|---|---|---|---|---|
| U1 VN7140AS | 0 | 270 | U5 USBLC6 | 90 | 0 |
| U3 LM74502 | 0 | 270 | U7 TPS2116 | 0 | 270 |
| U4 TPS560430 | −90 | 90 | Q1 AO4882 | 90 | 0 |
| J2 USB-C | −90 | 270 (centroid shifted 1.31 mm) | others | — | same as KiCad |


### 0.5 Cost estimate (JLC Economic PCBA, prices pulled from JLC's parts API on 2026-12-27)

These are 2-layer, 1.6 mm, HASL boards. All parts are top side, with 262 SMD joints and 4 hand-soldered THT joints (J5/J6) per board. Excludes shipping, taxes and import duties.

| Qty assembled | Parts | Assembly fees | PCB | **Total** | **Per board** |
|---|---|---|---|---|---|
| **2 (minimum)** | $36.39 | $53.67 | $2.00 | **$92.06** | **$46.03** |
| 5 | $72.16 | $55.13 | $2.00 | $129.29 | $25.86 |
| 10 | $117.35 | $57.57 | $5.00 | $179.92 | $17.99 |
| 30 | $315.70 | $67.34 | $17.00 | $400.04 | $13.33 |

Fees:
- **Fixed per order:** setup $8.18 and stencil $1.53.
- **Extended parts:** **14 unique extended parts × $3.07 = $42.98**. This is most of the fee line and does not grow with quantity.
- **Joints:** $0.0016 per SMD joint and about $0.017 per hand-soldered joint.

After the fixed costs, each additional board costs about $10–11, of which the ESP32-S3 module is about $4.70.

Things that move the number:
- JLC's API does not say which extended parts are "preferred extended" (no loading fee), so the real quote can come in lower.
- If Economic refuses the THT terminals, either hand-solder J5/J6 (about $0.30 of parts, which also saves one $3.07 extended fee) or use Standard PCBA (setup about $25.56).
- Two of the forced minimum buys add cost: USB4105 (9 pcs, about $9.65) and the ESP32 module.

---

# Original rev 1.1 review

## 1. Summary

The board should not go to JLCPCB assembly as it stands. There are three likely board-killers and several current-capacity problems on the brake-light path:

1. **U4 (TPS560430X3F) is a fixed 3.3 V part, but it has an adjustable-style FB divider (R21 51k / R3 22.1k).** If X3F is really what gets placed, the 3V3B rail will probably regulate far above 3.3 V and destroy U7, U2 and U8. Either change the part to the adjustable **TPS560430XF** or remove the divider.
2. **The unidirectional TVS (U1, TVS1400) defeats the LTC4365's reverse-polarity protection.** If the battery is connected backwards, U1 is forward-biased straight across the input, and either the TVS or the fuse fails. Its 16.2 V minimum breakdown is also *below* the 18 V OV trip, so a failing regulator/rectifier would hold the TVS in DC breakdown.
3. **The whole lamp-current path is routed in 0.2–0.3 mm traces.** That includes the U9 common-source link (0.2 mm), the 12 V input and +12V (0.3 mm), and the IC1 exposed pad, which has no thermal copper or vias. At a 21 W bulb's ~1.75 A, these traces and IC1 will run hot inside a sealed case.

The rest of the circuit is well thought out: back-to-back FET reverse and OV protection, a priority power mux, USB-C with correct CC resistors and ESD, and native USB programming on the ESP32-S3. ERC is clean (0 errors, 0 warnings). DRC has 0 unconnected items. Its 44 violations are all excluded mask-bridge or silkscreen items, plus duplicate `REF**` names on the mounting holes.

The schematic has **no LCSC part numbers**, and the DigiKey part numbers it does have often don't match the symbol values (Section 4.3). For an assembly order, this BOM data has to be rebuilt from scratch.

## 2. Design overview

| Block | Ref | Part | Function |
|---|---|---|---|
| Input | J5 | Phoenix 1988820 (4-pos, 3.5 mm, THT) | Pin 1 = +12 V in, 2/4 = GND, 3 = brake-lamp out |
| Fuse | F1 | Bourns SF-0603FP300-2 (3 A) | Input fuse |
| Surge | U1 | TI TVS1400DRV | Flat-clamp TVS, 14 V VRWM |
| Protection | U3 + U9 | LTC4365 + Si7216DN (dual N, back-to-back) | Reverse-polarity, UV ≈ 5.1 V, OV ≈ 18.0 V |
| Bypass | R16 | 0 Ω "DNC" | Optional bypass of U3/U9 (must not be fitted) |
| Buck | U4, L1 | TPS560430X3F, 12 µH CDRH127 | +12V → +3V3B |
| USB LDO | U6 | TLV75801P (adj.) | VBUS → +3V3U (R11 1M / R12 200k → 3.30 V) |
| Mux | U7 | TPS2116 | Priority: 3V3B over 3V3U → +3.3V |
| MCU | U2 | ESP32-S3-MINI-1-N8 | Native USB on IO19/IO20; IO40 drives lamp |
| Lamp driver | IC1 | ROHM BV1HJ180EFJ-CE2 | 1-ch high-side switch, ~180 mΩ |
| Sensor | U8 | MEMSIC MC3419 | I²C accelerometer (IO17 SDA / IO18 SCL), address pin tied to GND |
| USB | J2, U5 | GCT USB4105-GF-A, ESD7104 | USB-C 2.0, 5.1k CC pulldowns |
| UI | BOOT1, RESET1, D1, D2 | TS02 tact switches, LEDs | D1 mirrors the lamp output, D2 = 3.3 V power |

Calculated set points (from the netlist):
- LTC4365 UV/OV divider (R2 2.74M / R1 215k / R20 84.5k, 0.5 V thresholds): **UV ≈ 5.07 V, OV ≈ 17.98 V.**
- TPS2116 PR1 = 3.3 V × 100k / 300k = **1.10 V** against a VREF of 0.92 / 1.00 / 1.08 V (min/typ/max).
- TLV75801P: 0.55 V × (1 + 1M/200k) = **3.30 V.**

## 3. Schematic findings

Severity: **Critical** = likely to destroy parts or prevent operation · **High** = will misbehave in normal use or fail in the field · **Medium** = margin, reliability or EMI · **Low** = cleanup.

### Critical

**C1. U4 fixed-output part with an external divider.** TI's comparison table lists TPS560430**X3F** as "1.1 MHz FPWM, fixed 3.3 V". The divider in the schematic is the adjustable-version value from TI's Table 1 (RFBT 51k, RFBB 22.1k for 3.3 V). On a fixed part the FB pin is the output-sense input to an internal divider, so FB sees only 0.30 × VOUT. The loop would then drive VOUT toward ~10.9 V, limited only by VIN. TPS2116 is rated to 5.5 V and the ESP32 to 3.6 V.
- Fix, option A (recommended): change U4 to **TPS560430XFDBVR** (1.1 MHz FPWM, adjustable) and keep R21/R3 and the 12 µH inductor.
- Fix, option B: keep X3F, replace R21 with 0 Ω (FB tied to VOUT), and set R3 to DNP. Confirm against the X3F pin description first.
- Check the rev 1 board: if the hand-built board measured 3.3 V on +3V3B, the part actually fitted was an adjustable variant. Make the BOM match that.

**C2. TVS1400 vs. reverse polarity and OV coordination.** U1 is unidirectional (IN on pins 4–6, GND on 1–3 and the exposed pad). It sits ahead of the LTC4365, so a reversed battery forward-biases it. Its DC forward current is rated 500 mA, and F1 needs >3 A to open, so U1 will likely fail first. Its breakdown is 16.2 V min / 16.9 V typ, below the 18 V OV trip. Its DC breakdown current is only 23 mA max. Motorcycle regulator/rectifiers commonly fail high, at 15–18 V.
- Fix: use a **bidirectional** TVS rated above the OV trip. Examples are an SMBJ/SMAJ22CA–26CA or a TI TVS2200-class part; check bidirectional availability. The LTC4365 is rated ±60 V / −40 V, so it can absorb what gets past the TVS.
- Also lower OV to ~16 V so the board disconnects before the TVS conducts. For example, R20 → 95.3k gives 16.0 V; recompute UV with the final values.

### High

**H1. No hardware brake-switch input and no fail-safe.** The only inputs are 12 V and GND. The lamp is lit only while firmware drives IO40 high.
- If the board is powered from the brake switch, the light comes on only after LTC4365 start-up, buck soft-start and ESP32 boot (typically 100–300 ms). That is a visible delay on a safety light.
- If it is powered constantly, a firmware hang or brown-out leaves the brake light dark.
- Fix: add an opto- or divider-isolated brake-switch sense input to a GPIO. Add a hardware path so the lamp is on whenever the switch is pressed, independent of the MCU, for example a diode-OR into IC1 IN. The MCU then only adds the flashing/deceleration behavior on top.

**H2. GPIO0 capacitor (C10) may force download mode on every power-up.** GPIO0 is a strapping pin sampled when EN rises. C10 sits on GPIO0 with only the ~45 kΩ internal pull-up to charge it. With the DigiKey part ordered (1 µF), GPIO0 needs ~60 ms to reach a logic high, while EN (R10 10k × C7) releases in ~10–15 ms. The ESP32 would then start in ROM download mode instead of running firmware.
- Fix: set C10 to DNP, or add an external 10k pull-up on GPIO0. Espressif's reference designs have no capacitor on GPIO0.
- Set C7 explicitly to **1 µF**, Espressif's recommended EN RC with 10k. The schematic says 0.1 µF while the DigiKey part ordered is 1 µF.

**H3. IC1 GND resistor (R5, 1 kΩ) shifts the logic threshold.** IC1's IN threshold is referenced to its own GND pin. When the switch is on, its ground current (typically mA-range in high-side switches) flows through 1 kΩ and lifts that reference by roughly 1–3 V. A 3.3 V GPIO may then fail to turn the switch on reliably, or hold it on. ROHM's datasheet would not load during this review, so check the recommended GND network in the BV1HJ180 application circuit. If ROHM doesn't call for one, replace R5 with 0 Ω. If it does, use ROHM's value.

**H4. Lamp current vs. IC1 rating.** ROHM lists a 2 A minimum overcurrent limit, 180 mΩ typical / 400 mΩ maximum on-resistance, and 28 V maximum supply. A 21 W incandescent bulb draws ~1.75 A steady with 5–10× cold inrush. That is close to the limit, so IC1 will current-limit on every turn-on. Steady dissipation is 0.55 W typical and up to ~1.2 W hot.
- That is fine for an **LED** brake lamp (typically <0.5 A).
- For incandescent bulbs, use a higher-current switch, for example a 50–80 mΩ class part. Either way, give IC1 thermal copper (Section 5).

### Medium

**M1. TPS2116 PR1 threshold margin.** PR1 = 1.10 V at a nominal 3.30 V, against a VREF max of 1.08 V, which leaves 20 mV. At the buck's 3.25 V minimum, PR1 is 1.083 V, so a worst-case U7 could hand over to USB, or chatter, while 12 V is present. Change R14 to 180k (with R15 = 100k): PR1 becomes 1.18 V and switchover lands at 2.6–3.05 V.

**M2. Buck input capacitor.** C12 is 2.2 µF 25 V 0805. TI asks for a rating of twice VIN max (36 V+ with OV at 18 V), plus a separate 0.1 µF high-frequency cap. A 25 V 0805 ceramic keeps well under 1 µF at 14 V, and +12V has no other bulk capacitance. Use 4.7 µF 50 V (1206) plus 100 nF 50 V next to the VIN/GND pins. Also consider 10–47 µF bulk (an electrolytic or polymer) on +12V for the long wiring harness.

**M3. Accelerometer interrupts not connected.** MC3419 INT1/INT2 are open. Routing INT1 to a free RTC-capable GPIO (IO1–IO21) lets firmware wake from deep sleep on motion instead of polling I²C. It costs one trace.

**M4. Diagnostics unused.** IC1 ST1/ST2 (open-load/fault), U3 FAULT and U7 ST are all unconnected. A bulb-out indication is valuable on a brake light. Route ST to a GPIO, with a pull-up if the pin is open-drain.

**M5. No UART or test access.** TXD0/RXD0 are not broken out and there are no test points. USB-CDC and the ROM USB-download mode cover programming. Add test pads for +12V, +3V3B, +3V3U, +3.3V, GND and TXD0 for bring-up.

### Low

- **R16 "0 Ohm – DNC"** has no `DNP` attribute, so it would be exported to the BOM and placement file. JLCPCB would place it and bypass the whole protection circuit. Mark it **DNP** and "Exclude from BOM / position files".
- `R7`/`R13` = 85 Ω is not a standard value. Use 82 Ω (E24) or 86.6 Ω (E96) so a JLC basic part fits.
- Mounting holes are all `REF**`, which causes the DRC duplicate/extra-footprint warnings. Rename them H1–H4.
- The footprint libraries `1_MyLibrary` and `1_BikeLights` are not in a project `fp-lib-table`. This doesn't matter for fabrication, but you can't update footprints from a library. Add a project fp-lib-table pointing at `Imports/`.

## 4. Part choice review

### 4.1 Component-by-component

| Ref | Part | Verdict | Notes / action |
|---|---|---|---|
| U4 | TPS560430X3FDBVR | **Change** | Switch to TPS560430XFDBVR (C1). 36 V / 600 mA rating is fine for an ESP32 load. |
| L1 | Bourns CDRH127NP-120MC | **Change** | 12 µH is the correct value (TI Table 1), but this is a 12×12 mm, multi-amp part for a 600 mA buck. Use a 12 µH, ≥1.5 A Isat shielded part in a 5×5 or 6×6 mm package that JLC stocks; needs a footprint change. |
| U1 | TVS1400DRV | **Change** | Bidirectional TVS with VBR > OV trip (C2). |
| C12 | 2.2 µF 25 V 0805 | **Change** | 4.7 µF 50 V 1206 + 100 nF (M2). |
| C2 | "0.1 µF" CB | OK as drawn | TI: 0.1 µF ≥16 V. The DigiKey number ordered was a 1 µF 10 V part; don't copy it. |
| C1 | 22 µF 10 V X7R 0805 | OK | Matches TI's output-cap recommendation. |
| U3 | LTC4365CDDB | OK, costly | Works, but ADI parts on LCSC tend to be expensive or out of stock. TI **LM74502** (65 V, back-to-back FET drive, OV/UV, SOT-23-8) is a cheaper, widely stocked alternative if you re-spin this block. |
| U9 | Si7216DN (dual N, 40 V, PowerPAK 1212-8) | OK | Right topology (common source). Check LCSC stock; any 40 V dual-N PowerPAK 1212 or SO-8 with the same pinout works. |
| IC1 | BV1HJ180EFJ-CE2 | OK for LED lamps | Marginal for incandescent (H4). Fix the GND resistor (H3) and the thermal copper. |
| F1 | SF-0603FP300-2 | Check | Confirm its voltage rating against 18 V+ (0603 chip fuses are often 24–32 V). The traces feeding it (0.3 mm) currently carry less than the 3 A fuse rating; widen them (Section 5). |
| U7 | TPS2116DRLR | OK | Pinout and MODE-to-VIN1 priority wiring match TI. Fix the PR1 margin (M1). |
| U6 | TLV75801PDRV | OK | Output set point is correct. |
| U5 | ESD7104MUTAG | OK | Low-capacitance 4-line ESD for D+/D−/VBUS. |
| U2 | ESP32-S3-MINI-1-N8 | OK | Stocked at LCSC. See the antenna placement note (P6). |
| U8 | MC3419 | OK | LGA-12, 2×2 mm, 0.5 mm pitch; JLC can place it. Order assembly with stencil. |
| J2 | GCT USB4105-GF-A | Check stock | Has THT shell tabs. If LCSC lacks it, a common 16-pin USB-C 2.0 mid-mount/top-mount from LCSC needs a footprint swap. |
| J5 | Phoenix 1988820 | THT | Either JLC THT assembly (extra fee) or hand-solder it. Check that the 3.5 mm pitch terminal is rated for the lamp current (it is rated well above 2 A). |
| BOOT1/RESET1 | TS02-66-43-BK-260-LCR-D | Check stock | SMD 6×6 tact switch. LCSC has many drop-in 6×6 SMD equivalents. |
| D1/D2, R*, C* | 0805 passives / LEDs | OK | Almost all can be JLC **Basic** parts (no per-part setup fee). |

### 4.2 Values to verify against datasheets I could not load

The ADI, Bourns, ROHM and Espressif PDFs failed to load during this review. Check these by hand:
- LTC4365 DDB pin numbering vs. the imported footprint. The footprint has pad 1 GND, 2 OV, 3 UV, 4 VIN, 5 GATE, 6 VOUT, 7 FAULT, 8 SHDN, 9 EP.
- LTC4365 SHDN: R4 is 510k to VIN. Check the datasheet's recommended connection.
- BV1HJ180 pinout. The footprint has pad 1 IN, 2 GND, 3/4 ST, 5–8 OUT, 9 EP = VBB. Also check the IN thresholds and the GND network (H3).
- SF-0603FP300-2 voltage rating.

### 4.3 The existing DigiKey BOM (`MotorcycleBLC.csv` / DKPN fields) contains wrong parts

| Refs | Symbol value | DKPN in schematic | That DKPN is actually |
|---|---|---|---|
| C2, C5, C7, C10, C11 | 0.1 µF | 478-KGM21AR71A105KU | **1 µF** 10 V |
| R8, R9 | 5.1k | P10ADCT-ND | **10 Ω** (same number as R6) |
| R7, R13 | 85 Ω | RG20P100BCT-ND | **100 Ω** |

Delete the `DKPN`/`DGKNM` fields, or at least don't rely on them, when building the JLC BOM.

## 5. PCB layout findings

Board: 77 × 62 mm, 2 layers, 1.6 mm, GND pours on F.Cu and B.Cu. The board has 336 track segments and 30 vias, of which only **4 are GND**.

### High

**P1. Lamp current path is undersized.** Current flows J5.1 → F1 → U9 D1 → S1→S2 → D2 → +12V → IC1 VBB → OUT → J5.3.

| Net | Width now | What it carries |
|---|---|---|
| /12V_1, /12V_2, +12V | 0.30 mm | Full lamp current + logic |
| Net-(U9-S1) (S1↔S2 link) | **0.20 mm** | Full lamp current |
| /BrakeLight | 0.60 mm, 1 via (0.3 mm drill) | Full lamp current |

In 1 oz external copper, 0.3 mm carries roughly 1 A at a 10 °C rise. 1.75 A gives a ~30 °C+ rise, and the 0.2 mm source link is worse. The 0.3 mm traces also carry less current than the 3 A fuse, so a fault could burn a trace before the fuse opens.
- Fix: route this path as ≥1.5–2 mm traces or filled zones. Join U9 pads 1 and 3 with a small copper polygon. Use 3–4 vias wherever the path changes layer. Consider 2 oz copper.

**P2. IC1 has no thermal relief path.** Its exposed pad (VBB = +12V, 2.4 × 3.2 mm) connects only through a 0.3 mm trace, with no copper pour and no vias. Add a +12V copper area around it on F.Cu, plus 6–9 vias (0.3 mm) to a +12V pour on B.Cu. Keep this pour separate from GND.

**P3. Very little GND stitching.** Two GND pours tied together by 4 vias and the THT pins means long return paths and pour islands. Add stitching vias every ~5 mm around the board edge, the buck, the USB connector and the ESP32 module ground pads.

### Medium

**P4. Buck loop layout.** U4 (99.5, 68.0) is 4.5 mm from its input cap C12, 12 mm from L1 via a 0.6 mm SW trace, and C1 sits ~10 mm from L1. Both the hot loop (VIN–C12–GND) and the SW node are large, which hurts EMI and the ESP32 radio, and this is a 1.1 MHz hard-switching FPWM converter. Put C12 (plus 100 nF) directly at pins 5/2, keep SW short, and place L1 and C1 next to U4. A smaller L1 (Section 4) makes this easy.

**P5. Bootstrap cap through vias.** CB (C2) is routed through 2 vias. Put C2 on the same layer, directly between pins 1 and 6.

**P6. ESP32 antenna is mid-board.** The module's antenna keep-out (x 88.8–104.2, y 81.3–86.4) is ~27 mm in from the top edge. The buck (U4/L1), RESET1, IC1 and both GND pours surround it. Espressif recommends the antenna at the board edge, ideally overhanging, with no copper or metal nearby. The case also matters: make sure the lid over the antenna is plastic. If Wi-Fi/BLE range matters, rotate or move U2 so the antenna faces the free board edge.

**P7. USB D+/D− routing.** The pair is 0.2 mm, uncoupled, with 3 vias per line. Full-speed USB (12 Mb/s) tolerates this, but you can shorten it and drop the vias.

### Low

- U8 and U7 mask-bridge DRC errors are excluded. That is expected for 0.5 mm-pitch parts, and JLC will gang-relieve the mask. Nothing to do.
- Silkscreen overlaps the U8 pads; JLC clips it automatically.
- The gerbers in the repo are for rev 1.1. Regenerate everything after the changes.

## 6. JLCPCB assembly preparation

### 6.1 Schematic data

1. Add an **`LCSC`** field to every placed symbol (for example `C12345`). JLC's BOM tool and the KiCad JLC plugins map this field automatically. In the JLC parts library, prefer **Basic** parts for passives, since Extended parts carry a per-unique-part setup fee. All the ICs, L1, F1, the switches and J2 will be Extended.
2. Set R16 to **DNP** + "Exclude from BOM" + "Exclude from position files". Do the same for C10 if you drop it (H2).
3. Set the "Exclude from position files" attribute on J5 if you'll hand-solder it.
4. Drop or fix the stale `DKPN` fields (Section 4.3).

### 6.2 Exports (KiCad 9)

- **Gerbers + drill:** Plot as before (the `.kicad_dru` already holds JLC rules), then zip.
- **BOM:** Export with columns `Comment` (Value), `Designator` (Reference), `Footprint`, `LCSC`, grouped by Value + Footprint + LCSC. The header names must match what JLC expects.
- **CPL:** Use File → Fabrication Outputs → Component Placement, CSV, mm, front side, with "Use drill/place file origin" off. Rename the columns `Ref, PosX, PosY, Rot, Side` → `Designator, Mid X, Mid Y, Rotation, Layer`. KiCad writes negative Y values; JLC accepts them.
- Or install the **Fabrication Toolkit** or **KiCAD JLCPCB tools** plugin, which writes all three files in JLC format and handles rotation offsets.

### 6.3 Rotation and orientation check

Footprints imported from SnapEDA or Ultra Librarian often have a 0° orientation that differs from JLC's, so expect rotation corrections on U2, U3, U4, U5, U7, U8, U9, IC1, J2, BOOT1 and RESET1. In JLC's placement preview, check pin 1 and polarity on every IC, both LEDs (D1/D2: 1 = K) and the USB connector before you pay. The plugins above support a per-part rotation-offset field (for example `JLC_ROT`).

### 6.4 Order settings

- 2 layers, 1.6 mm, 1 oz is fine *if* P1/P2 are fixed with wide copper; otherwise choose 2 oz.
- Assembly on the top side only, since all SMD parts are on top.
- **Standard** PCBA is needed for U8 (LGA), U3/U9 (DFN/PowerPAK) and the 0.5 mm-pitch parts. Economic PCBA may reject the LGA or the THT tabs.
- Through-hole parts: J5 (and J2's shell tabs). Either select THT assembly or plan to hand-solder J5.

## 7. Action checklist before ordering

- [ ] Change U4 to TPS560430XFDBVR (or remove the FB divider for X3F); confirm against what worked on rev 1 (C1)
- [ ] Replace U1 with a bidirectional TVS whose VBR is above the OV trip; drop OV to ~16 V (C2)
- [ ] Decide on a brake-switch sense input and a hardware fail-safe lamp path (H1)
- [ ] Set C10 to DNP or add a 10k GPIO0 pull-up; set C7 = 1 µF (H2)
- [ ] Check BV1HJ180's GND network; set R5 to 0 Ω or ROHM's value (H3)
- [ ] Confirm lamp type (LED vs. 21 W bulb); upsize IC1 if incandescent (H4)
- [ ] R14 → 180k for PR1 margin (M1)
- [ ] C12 → 4.7 µF 50 V + 100 nF; add bulk on +12V (M2)
- [ ] Route MC3419 INT1 and IC1 ST to GPIOs; add test pads (M3–M5)
- [ ] Replace L1 with a compact 12 µH ≥1.5 A shielded inductor; rework the buck layout (P4, P5)
- [ ] Widen the whole lamp path to ≥1.5 mm or pours; join U9 S1/S2 with copper; use multiple vias (P1)
- [ ] Add +12V thermal copper and vias under IC1 (P2)
- [ ] Add GND stitching vias (P3)
- [ ] Consider moving U2 so the antenna sits at the board edge (P6)
- [ ] Mark R16 DNP; fix 85 Ω → 82 Ω; rename mounting holes; add a project fp-lib-table
- [ ] Add LCSC part numbers to every symbol; remove the wrong DKPNs
- [ ] Re-run ERC/DRC, regenerate gerbers, BOM and CPL; check rotations in JLC's preview
- [ ] Verify the LTC4365, BV1HJ180 and SF-0603 details listed in Section 4.2

## Sources

- TI TPS560430 datasheet — device comparison table (X3F = 1.1 MHz FPWM fixed 3.3 V), VREF 1.00 V, Table 1 (12 µH / 22 µF / 51k / 22.1k for 3.3 V), CIN and CBOOT guidance: https://www.ti.com/product/TPS560430
- TI TPS2116 datasheet — pinout, MODE/PR1 behavior, VREF 0.92/1.00/1.08 V: https://www.ti.com/product/TPS2116
- TI TVS1400 datasheet — VRWM 14 V, VBR 16.2/16.9/17.8 V, DC breakdown current 23 mA, DC forward current 500 mA: https://www.ti.com/product/TVS1400
- ROHM BV1HJ180EFJ-C product page — 180 mΩ typ / 400 mΩ max, 2 A min overcurrent limit, 28 V max supply: https://www.rohm.com/products/power-management/power-switches/intelligent-power-devices/high-side-switches/bv1hj180efj-c-product
- Vishay Si7216DN product page — dual N-channel 40 V, PowerPAK 1212-8: https://www.vishay.com/en/product/73771/
- KiCad 9 `kicad-cli` ERC/DRC/netlist runs on the project files (2026-12-27).
