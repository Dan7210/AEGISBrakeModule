# Ordering AEGIS rev 5.1 from JLCPCB (PCB + Economic assembly)

This folder has the three files JLCPCB needs:

| File | Upload where | What it is |
|---|---|---|
| `AEGIS_rev5_gerbers.zip` | step 1 | Gerbers (copper, mask, silk, paste, outline) and PTH/NPTH drill, KiCad 10 |
| `AEGIS_BOM_JLCPCB.csv` | step 3 | Bill of materials: `Comment, Designator, Footprint, LCSC Part #`. 22 lines |
| `AEGIS_CPL_JLCPCB.csv` | step 3 | Placement file: 48 parts, top side, rotations already corrected for JLC's part models |

The harness pads (J1), test pads, mounting holes and the logo are not parts, so they are in neither file. You solder the three bike wires to J1 yourself (see the enclosure README).

## 0. Before you start

1. **Check stock.** Parts sell out; the BSP762T and a terminal block did while rev 2/3 were being made.
   - Search the parts that have the least stock at <https://jlcpcb.com/parts>. On 2026-12-28 these were: SMBJ20CA `C19077576` (**about 400 left**), MMA8451QR1 `C118083` (3,850), CH32X035G8U6 `C7437027` (4,950) and VN7140ASTR `C443994` (7,000).
   - If `C19077576` runs out, the fallback is `C19077577`: SMBJ22CA, from the same maker, in the same SMB package, also a Preferred part. Its slightly higher clamp is still well inside the VN7140AS's 40 V rating. Change `TVS` in `tools/pcbgen/design.py` and rebuild.
   - While you're there, check that every part's page still says **PCBA Type: Economic and Standard**.
   - If one is out, step 3 will flag it as a shortage. Stop there and fix the design rather than leave a part off. F1, D3, D4, D5 and U1 are safety parts.
2. **Optional re-check in KiCad 10.**
   - Open `MotorcycleBLC.kicad_pro`.
   - Run ERC: expect 0 errors and 0 warnings.
   - Run DRC with *Test for parity between PCB and schematic* ticked: expect 0 violations and 0 unconnected items.
   - If you change anything, regenerate the files (see the end of this guide).

## 1. Upload the Gerbers and set the PCB options

Go to <https://jlcpcb.com>, click **Order now**, then **Add gerber file**, and pick `AEGIS_rev5_gerbers.zip`. The viewer should show a 40.1 × 30.1 mm two-layer board.

Set the board options. The cheapest choices are shown; anything not listed can stay at its default.

| Option | Setting |
|---|---|
| Base material | FR-4 |
| Layers | 2 |
| Dimensions | 40.1 × 30.1 mm (auto-detected) |
| PCB qty | 5 (the minimum; assembly can be fewer, see step 2) |
| Product type | Industrial/Consumer electronics |
| Different design | 1 |
| Delivery format | Single PCB |
| PCB thickness | 1.6 mm |
| PCB color | Green (other colours cost more or take longer) |
| Silkscreen | White |
| Surface finish | HASL (with lead) is cheapest. LeadFree HASL costs a little more; ENIG is not needed |
| Outer copper weight | 1 oz. The lamp current, at most about 1–2 A for LED lamps, uses 1.2–1.5 mm traces, which is ample |
| Via covering | Tented |
| Min via hole / diameter | 0.3 / 0.6 mm (the design's minimums, so no surcharge) |
| Board outline tolerance | ±0.2 mm (default) |
| Mark on PCB | Default is fine. "Remove mark" puts no order number on the board, sometimes for a fee |
| Electrical test | Flying probe (free) |
| Gold fingers / castellated holes / edge plating | No |

## 2. Turn on PCB assembly

Switch **PCB Assembly** on, below the PCB options.

| Option | Setting |
|---|---|
| PCBA type | **Economic.** Every part's page says *Economic and Standard*. If JLC still forces Standard, note which part it names and check that part's page |
| Assembly side | **Top side** (every part is on the top) |
| PCBA qty | **2** is the minimum and cheapest per order. 5 brings the price per board down a lot |
| Tooling holes | Added by JLCPCB. They go in the panel rails, not the board |
| Confirm parts placement | **Yes.** A JLC engineer checks rotations and polarity before soldering; it's cheap insurance for the LEDs, diodes and ICs |
| Edge rails / panel | Let JLC add them if it asks |

Click **NEXT**. JLC shows the bare-board render; click **NEXT** again.

## 3. Upload the BOM and placement files

1. **Add BOM file:** `AEGIS_BOM_JLCPCB.csv`.
2. **Add CPL file:** `AEGIS_CPL_JLCPCB.csv`.
3. Click **Process BOM & CPL**.

JLC lists every line of the BOM. Check that:
- **Every line is matched and ticked.** You should see 22 BOM lines and 48 placements. Rev 5.1 adds C24, a second copy of C18 (C13585), so the line count is unchanged.
- **No line says "shortage" or "not enough stock".** If one does, stop and swap the part rather than leave it off.
- **5 lines show "Extended part":** F1, J2, U1 (VN7140AS), U2 (CH32X035) and U8 (MMA8451Q). Each costs about $3.09 to load, per order. That's expected and already in the quote. D3/D4 (SMBJ20CA) are Extended but *Preferred*, so they carry no fee. Everything else is Basic.
- **The MPN matches the Comment column**, for example SS54 → `C22452` and VN7140ASTR → `C443994`.
- **A "parts not in the BOM" warning** for J1, the test pads (TP1–TP4), the mounting holes (H1, H2) and the logo is fine. They aren't components.
- **No hand-soldering line.** Rev 5 has no through-hole parts. The USB-C shell legs are soldered with the SMT parts (pin-in-paste).

Click **NEXT**.

## 4. Check the placement preview

JLC draws its part models over the board. Zoom in and check:

| Part | Check |
|---|---|
| U2 (CH32X035, QFN-28 4 × 4 mm) | Pin-1 corner at the **top left**, next to the silkscreen marker |
| U1 (VN7140AS) | SOIC-8 pin-1 dot at the top left, matching the silkscreen dot |
| U4 (L78M05, DPAK) | Tab on the right; the two leads on the left |
| U5 (XC6206, SOT-23) | Two pins on the left, one on the right |
| U8 (MMA8451Q, QFN-16 3 × 3 mm) | Pin-1 corner at the top left, next to the silkscreen marker |
| D5 (SS54) | **Cathode band on the right**, towards C18 (the +12V side). Reversed, the board gets no power |
| D7 (B5819W) | Cathode band on the **left**, towards C12 and U5 |
| D8 (B5819W) | Cathode band at the **bottom**, towards the board edge |
| D1, D2 (LEDs) | Cathode (GND) at the bottom, matching the silkscreen bar |
| D3, D4 (SMBJ20CA) | Bidirectional, so either way is electrically OK, but the body should sit on its pads |
| J2 (USB-C) | Shell at the left board edge, pins over their pads |
| SW1, F1 | Body centred on the pads |

The rotations in the CPL file were already corrected against JLC's models; `tools/pcbgen/cpl_report.txt` lists them. JLC's SS54 footprint numbers its pads the other way round from KiCad's, and the CPL allows for that. If anything still looks rotated, tell the engineer in the order notes, e.g. "D5 cathode band should be on the right, towards C18". With **Confirm parts placement** on, they will also send a confirmation to approve before soldering.

Click **NEXT**.

## 5. Quote, customs and checkout

1. **Product description.** Choose something like *Research / Education / DIY → Consumer electronics → Automotive lighting controller*. This is used for customs (HS code).
2. **Check the quote.** For comparison, JLC quoted rev 2 on Standard assembly at $174.82 and rev 3 on Economic at $120.41, both for 5 boards. Rev 4 (ESP32 + Tokmas accelerometer) was quoted at $79.79 for 5. There should be **no X-ray Inspection line**, and no "processing of this component is difficult" note (that was the ESP32 module). JLC quoted rev 5 at **$54.67 for 5** ($10.93 each) before shipping and tax: PCB $2.00, assembly $52.67 (parts $24.70, Extended-part fees $15.45, setup $8.24, stencil $1.55, SMT $1.37, nitrogen $0.91, placement check $0.45). See `rev5_cost_5boards.pdf` in the repo root. Rev 5.1 adds one placement of a Basic part (C24), which costs a few cents more.
3. **Save to cart**, then pay. The cheapest shipping is usually Global Standard Direct Line; DHL or FedEx is faster.
4. **Watch for emails.** JLC may send a **DFM question** (often about the USB connector's shell legs or locating holes) and the **placement confirmation**. Approve the placement within the deadline, or the order waits.

## 6. When the boards arrive

1. **Inspect** U1, U8, D5 and the USB connector for bridges, and check D5's cathode band is towards C18.
2. **Measure the 3.3 V rail on USB power.** Plug in USB-C only and check the 3V3 test pad (TP4) is 3.3 V. On USB alone the 12 V side stays unpowered (D7 stops USB feeding back into the regulator), VIN reads near 0 V, and the firmware refuses to drive the lamp below 8 V.
3. **Flash the firmware** over the same USB-C port. A new chip has no firmware, so the first time, hold **BOOT (SW1)** while plugging in USB, then release it. See `../../firmware/README.md`:
   ```
   cd firmware
   pio run -t upload        # first time: hold BOOT while plugging in USB; later, type 'bootloader' on the console first
   pio device monitor       # type: status
   ```
4. **Bench test with a 12 V supply and an LED lamp** (current-limited, about 1 A), soldered to J1: +12V, GND and BRAKE to the lamp:
   - Type `test 2` on the console. The lamp should light for 2 s.
   - Type `status`. It should show the lamp current and a brake-wire voltage near 12 V while the lamp is on. VIN reads about 0.4 V below the supply, because it is measured after D5.
   - With the lamp disconnected, reverse the supply leads for a moment: the board must stay dead (D5 blocks), and the 3V3 pad must read 0 V.
   - Put a scope on `LAMP_EN` (PC0) at power-up to check it stays low.
5. **Protect the board before fitting it to the bike.** Brush on conformal coating (acrylic or silicone), keeping it off the USB-C connector and the BOOT button. Mount it in the case, then do the first-ride calibration described in the firmware README.

## Regenerating the files after a design change

The whole board is generated from `tools/pcbgen/design.py`. From `tools/pcbgen/`, with KiCad 10:

```
./build.sh fromses install        # rebuild using the saved autorouter session, then install and re-export
FREEROUTING_JAR=/path/to/freerouting-2.6.0.jar ./build.sh route install   # after moving parts: re-run the autorouter
```

`install` copies the schematic, board, BOM and CPL into `MotorcycleBLC/`, exports the Gerbers and drill files, and rebuilds `jlcpcb/AEGIS_rev5_gerbers.zip`.

The BOM and CPL carry JLC-specific rotation and centroid corrections (J2's centroid is offset by 1.57 mm, several parts are rotated, and D5's pads are swapped), so a plain KiCad position export is **not** a drop-in replacement.
