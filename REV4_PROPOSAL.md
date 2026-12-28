# AEGIS rev 4 proposal: lower cost, smaller board, still Economic PCBA

*Status: approved and built on branch `rev4-cost-size` (2026-12-28). The proposal below is kept as written; the outcome and the points where the build differs from it come first. `DESIGN_REVIEW_JLCPCB.md` section R4 has the details.*

## Outcome

| Item | Proposed | Built |
|---|---|---|
| Overvoltage cutoff (U3 + Q1) | Drop | Dropped |
| Reverse battery and brake-wire back-feed | B5819W on the logic supply + a diode in the VN7140 GND network | **SS54 (5 A, 40 V, Basic, `C22452`) in series with the whole 12 V rail**, feeding both the VN7140 and the buck. Approved after the failure-mode discussion: it also stops the bike's brake switch back-feeding the 12 V input through the VN7140's output body diode. The GND-network diode is then not needed; R5 stays |
| Harness | Solder pads | 3 solder pads, J1 (+12V, GND, BRAKE), 4.8 mm pitch, for 0.75 mm² (18 AWG) wire |
| BOOT / RESET | Buttons or test pads | Buttons kept |
| Accelerometer | Tokmas LIS2DH12TR | Built first with the Tokmas part `C55263869` (MC3479-type registers, its own driver). JLC's quote then added **$8.25 of X-ray inspection** for its LGA package, so U8 is now NXP's **MMA8451QR1** `C118083`: same QFN-16 land pattern as rev 3, 14-bit, 32-sample FIFO, no X-ray. Driver `firmware/lib/mma8451q` |
| Buck divider | 100k / 43k | 47k / 20k: 43k 0603 is Extended, 47k and 20k are Basic. VOUT = 3.35 V |
| Board | ≈ 50 × 38 mm | **52 × 38 mm**, two M2 holes |
| Enclosure | ≈ 66 × 52 × 15 mm | **75.5 × 50 × 23.6 mm** (83 × 57.4 across the corner bosses). The height stays because the M12 gland's locknut sets it, not the board |
| Cost, 5 boards | ≈ $68 | JLC quoted the Tokmas build at **$79.79**: the estimate missed the X-ray and placement-confirmation fees, and the Extended fee is now $3.09 a part. MMA8451Q build ≈ **$80.84** ($16.17 each); 8 Extended parts, no hand soldering |


## Summary

- **Cost:** about **$68 for 5 boards ($13.50 each)**, down from JLC's rev 3 quote of $120.41 ($24.08 each). That's about 44 % less.
- **Size:** the board shrinks from 77 × 62 mm to roughly **50 × 38 mm**, about 60 % less area. The enclosure shrinks from 100 × 73 × 23.6 mm to roughly **66 × 52 × 15 mm**.
- **Assembly:** every new part is listed by JLC as **"Economic and Standard"**. The board stays single-sided Economic assembly with no through-hole parts.
- **Safety:** the lamp-path protection that matters stays: fuse, TVS diodes, the protected VN7140 high-side driver, and reverse-battery survival. The change that needs your sign-off is in [Safety review](#safety-review).

## Where rev 3's money goes

From JLC's quote (`rev3_cost_5boards.pdf`) and BOM export:

| Charge (5 boards) | Rev 3 | What drives it |
|---|---:|---|
| Components | $61.62 | Five parts are 78 % of it: U2 ESP32 $15.18, U8 MMA8452Q $14.11, U4 buck $8.13, U3 LM74502 $5.33, U1 VN7140 $4.54 |
| Extended-parts fee | $40.17 | **15 unique Extended parts × ≈ $2.68** each. It's charged per part number, per order, however many boards |
| Setup + stencil | $9.79 | Fixed |
| Hand-soldering + manual assembly | $3.97 | The two through-hole terminal blocks J5/J6 |
| SMT assembly + nitrogen reflow | $2.86 | Per solder joint |
| PCB | $2.00 | Any board up to 100 × 100 mm costs the same |
| **Total** | **$120.41** | |

The extended-parts fee is the biggest single lever: every Extended part number we drop saves about $2.68 per order. The second lever is three overpriced chips (U8, U4, U3/Q1). The protection and USB power-path circuitry also takes up much of the board area.

## Proposed changes

### A. Cheaper versions of the same parts (low risk)

| Ref | Rev 3 | Rev 4 | Saving (5 boards) | Notes |
|---|---|---|---:|---|
| U4 | TPS560430**X3F**DBVR, fixed 3.3 V, $1.38 (C2071721) | TPS560430**X**DBVR, adjustable, **$0.40** (C524782) | ≈ $6.10 | Same die, pinout and footprint. Needs a feedback divider of two Basic resistors (Vref = 1.00 V; e.g. 100k/43k → 3.33 V). It runs in light-load power-saving mode, so it draws less while the bike is idling |
| U8 | MMA8452QR1, $2.82, **end of life** (C11360) | **LIS2DH12TR (Tokmas)**, **$0.68** (C55263869), 9.4k in stock | ≈ $10.70 | Pin-compatible clone of ST's LIS2DH12, the part rev 2 used. ST's own LIS2DH12 and the cheaper SC7A20H are **Standard only**; the Tokmas part is **Economic**. It has a FIFO buffer again, which the firmware can use. See the risks section |

### B. Remove circuitry (each removal drops an Extended part number)

| Removed | Why it can go | Replaced by | Saving (5 boards) |
|---|---|---|---:|
| **U3 LM74502 + Q1 AO4882** (+R1, R2, C4) | They provide reverse-battery protection and a 17.9 V overvoltage cutoff. Both jobs can be covered more cheaply; see [Safety review](#safety-review) | **D5 B5819W** (Basic, C8598) on the logic supply, plus a **Basic diode in the VN7140's GND network**, as ST's datasheet requires for reverse battery | $6.80 + 2 fees ($5.36) |
| **U6 TLV758 LDO + U7 TPS2116 power mux** (+R11, R12, R14, R15, R26, C9) | They exist only so the board runs from USB on the bench | **D7 B5819W** (same Basic part): USB 5 V feeds the buck input through a diode. The buck works from 4 V, so it makes 3.3 V from USB too. The lamp driver stays on the bike supply, so USB can never drive the lamp | $3.39 + 2 fees ($5.36) |
| **U5 USBLC6 ESD protection** | USB is reachable only with the lid off. You've confirmed it's a service port, not something riders touch. The ESP32-C3's own pin ESD protection is enough for occasional bench use | — | $1.16 + 1 fee ($2.68) |
| **J5/J6 screw terminals** (through-hole) | They're the tallest part on the board (11.6 mm), the reason for the enclosure's wiring bay, the only through-hole parts (the $3.97 hand-soldering and manual-assembly fees), and an Extended part number | **3 solder pads** (+12 V, GND, BRAKE) for 18–20 AWG wire, with a strain-relief hole pair for a zip tie. The harness is soldered once at install, the same as any sealed automotive module | $1.63 + 1 fee ($2.68) + $3.97 |

Power-good status: rev 3's mux status pin (PWR_ST) goes away. The firmware already reads the bike supply (VIN_SNS). If that reads about 0 V while the ESP32 is running, it's on USB power, so nothing is lost.

### C. Things I looked at and am not proposing

| Idea | Why not |
|---|---|
| ESP32-C3-MINI-1 module (smaller, $2.76) | **Standard only** on JLC |
| A bare ESP32-C3 chip ($1.91) instead of the module | Saves under $1 per board, but needs our own antenna circuit, crystal and RF layout with no tuning equipment, and loses the module's certification. Worth revisiting only for a run of hundreds |
| SC7A20H ($0.27), QMA6100P, KXTJ3 accelerometers | All **Standard only** |
| A cheaper 28 V buck such as the TPS54202 ($0.17) | Below the 32 V the TVS diode can let through during a load dump. The 36 V TPS560430 stays |
| Removing the fuse F1 | No Basic or preferred fuse exists, but this is the board's own short-circuit protection, so it stays (one $2.68 fee) |
| Basic inductor or TVS diodes | None in JLC's Basic library. These stay Extended |

## Cost estimate

| Charge (5 boards) | Rev 3 (JLC quote) | Rev 4 (estimate) |
|---|---:|---:|
| Components | $61.62 | ≈ $32.10 |
| Extended-parts fee | $40.17 (15 parts) | ≈ $21.40 (8 parts: D3/D4, F1, J2, L1, U1, U2, U4, U8) |
| Setup + stencil | $9.79 | $9.79 |
| Hand-soldering + manual assembly | $3.97 | $0 |
| SMT assembly + nitrogen reflow | $2.86 | ≈ $2.40 |
| PCB | $2.00 | $2.00 |
| **Total** | **$120.41** | **≈ $68 ($13.50/board)** |

- Rev 4 prices are JLC's live single-unit prices from today (2026-12-28). The extended fee uses the ≈ $2.68 per part from your quote.
- The ESP32 module ($13–15 per 5 boards) is now about 40 % of the component cost, and there's no Economic-eligible way around it.
- My rev 3 estimate was within about $2 of JLC's actual quote, so expect similar accuracy here.

## Making the board smaller

1. **Fewer parts.** About 25 fewer placements: U3, Q1, U5, U6, U7, J5, J6, R1, R2, R11, R12, R14, R15, R16, R26, C4, C9, C22, and others.
2. **No terminal blocks.** This removes a 20 × 8 mm footprint and the 12 mm wiring bay in the case.
3. **0603 instead of 0805** for resistors and 100 nF capacitors. All the values exist as Basic 0603 parts. The 10 µF and 22 µF capacitors stay 0805 so they keep their capacitance under bias.
4. **Two M3 mounting holes** diagonally instead of four.
5. **Optional:** replace the BOOT/RESET buttons (5.1 × 5.1 mm each) with three small test pads (IO9, EN, GND). The ESP32-C3 reprograms over USB without buttons, so the pads are only for recovery. Shorting IO9 to GND with tweezers while plugging in gives the same result.

Layout:
- **Shape:** the ESP32 module stays at one short edge with its antenna past the copper, and everything else packs into the remaining roughly 30 × 38 mm.
- **Profile:** the tallest parts become the ESP32 module and USB-C connector at about 3.2 mm.
- **Enclosure:** rebuilt from the same generator. Expect about **66 × 52 × 15 mm** with the same gland, gasket and light pipes.
- **Final size:** it will be whatever the layout achieves, but 50 × 38 mm is a realistic target for a single-sided, 2-layer board.

## Safety review

| Hazard | Rev 3 | Rev 4 |
|---|---|---|
| Short circuit on the board | 2 A fast fuse | Same |
| Load dump / transients | SMBJ20CA TVS, clamps ≤ 32.4 V | Same. Every part on the supply is rated above that: VN7140 38 V DC / 40 V transient, buck 36 V, B5819W 40 V |
| Reverse battery | Q1A FET blocks it | **B5819W** blocks it for the logic. The VN7140 survives per ST's datasheet with a diode/resistor GND network, and a Basic diode is added in series with R5 for this. With the battery reversed, an LED brake lamp is simply reverse-biased |
| Sustained overvoltage (failed charging regulator) | Q1B opens above 17.9 V | **No cutoff.** Every part is rated to 36 V, and above about 22 V the TVS conducts until the fuse blows, which is fail-safe |
| Short on the lamp wire | VN7140 current limit and thermal shutdown | Same |
| Bike brake light working if AEGIS fails | Independent of the board | Same: AEGIS only adds light |

**The trade to approve:**
- **What's lost:** the 17.9 V overvoltage cutoff.
- **What happens instead:** in that fault the board keeps running up to its parts' ratings. Past about 22 V the fuse blows.
- **Why I think it's acceptable:**
  - A regulator failure that high is already destroying the bike's battery and bulbs.
  - Rev 3's TVS also conducts at a 24 V jump start, the same as rev 4.
  - The VN7140 is an automotive part designed to sit directly on the battery.

If you'd rather keep the cutoff, we keep U3 + Q1. That costs about **$12** more per 5-board order ($6.80 parts + $5.36 fees), and it costs board area.

## Risks

1. **Clone accelerometer.**
   - **Risk:** Tokmas parts are less proven than ST's.
   - **Mitigation:** the footprint is ST's LIS2DH12, so a later run can switch to the genuine part with Standard assembly and no layout change. The firmware will accept either chip's ID. Rev 2's LIS2DH12 driver is in git history and will be restored.
   - **To verify:** check on the first boards that it streams cleanly at 200 Hz.
2. **No USB ESD protection.** Plug USB in only with the lid off and the bike off, as you'd do anyway.
3. **Soldered harness.** The installer solders 3 wires. That's permanent compared with screw terminals, but more vibration-proof.
4. **New layout.** The board is regenerated from `design.py` and re-routed, then gets the same ERC/DRC, parity and JLC rotation checks as rev 3.

## Firmware changes

- An LIS2DH12 driver replaces the MMA8452Q driver: restored from rev 2, with FIFO reads at 200 Hz.
- USB-only power is detected from VIN_SNS instead of PWR_ST, which frees IO4.
- The pin map is otherwise unchanged. I'll rerun the host simulation and the build.

## Decisions needed before I start

1. **Overvoltage cutoff:** drop it as proposed, or keep U3 + Q1 (+$12 per order)?
2. **Harness connection:** solder pads as proposed, or keep one 3-way screw terminal (+ about $8 per order, mostly the hand-soldering fee and an Extended part, and a taller case)?
3. **BOOT/RESET:** keep the two buttons, or replace them with test pads (smaller)?
4. **Accelerometer:** the Tokmas LIS2DH12 clone as proposed, or stay on the MMA8452Q (+$10.70 per order, end of life)?

## Sources

JLC's own part data, checked on 2026-12-28. Prices are JLC's 1–99 price; "PCBA Type" is from each part page:

| Part | LCSC | Price | Library | PCBA type |
|---|---|---:|---|---|
| TPS560430XDBVR | [C524782](https://jlcpcb.com/partdetail/x/C524782) | $0.40 | Extended | Economic and Standard |
| LIS2DH12TR (Tokmas) | [C55263869](https://jlcpcb.com/partdetail/x/C55263869) | $0.68 | Extended | Economic and Standard |
| B5819W | [C8598](https://jlcpcb.com/partdetail/x/C8598) | $0.02 | **Basic** | Economic and Standard |
| VN7140ASTR | [C443994](https://jlcpcb.com/partdetail/x/C443994) | — | Extended | Economic and Standard |
| TYPE-C-31-M-12 | [C165948](https://jlcpcb.com/partdetail/x/C165948) | — | Extended | Economic and Standard |
| ESP32-C3-MINI-1-N4 | [C2838502](https://jlcpcb.com/partdetail/x/C2838502) | $2.76 | Extended | **Standard only** |
| SC7A20HTR | [C19274408](https://jlcpcb.com/partdetail/x/C19274408) | $0.27 | Extended | **Standard only** |
| KXTJ3-1057 | [C442603](https://jlcpcb.com/partdetail/x/C442603) | $0.59 | Extended | **Standard only** |
| QMA6100P | [C2887190](https://jlcpcb.com/partdetail/x/C2887190) | $0.45 | Extended | **Standard only** |

Datasheets:
- [ST VN7140AS](https://www.st.com/resource/en/datasheet/vn7140as.pdf): GND pin "must be reverse battery protected by an external diode / resistor network"; VCC 38 V DC, 40 V clamped transient.
- TI TPS560430 (SLVSE22B): 4–36 V input, Vref 1.00 V ± 1.5 %.
