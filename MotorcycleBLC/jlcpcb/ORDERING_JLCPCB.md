# Ordering AEGIS rev 3 from JLCPCB (PCB + Economic assembly)

This folder has the three files JLCPCB needs:

| File | Upload where | What it is |
|---|---|---|
| `AEGIS_rev3_gerbers.zip` | step 1 | Gerbers (copper, mask, silk, paste, outline) and PTH/NPTH drill, KiCad 10.0.9 |
| `AEGIS_BOM_JLCPCB.csv` | step 3 | Bill of materials: `Comment, Designator, Footprint, LCSC Part #`. R16 is not listed (DNP) |
| `AEGIS_CPL_JLCPCB.csv` | step 3 | Placement file: 67 parts, top side, rotations already corrected for JLC's part models |

## 0. Before you start

1. **Check stock.** Parts sell out; the BSP762T and the 4-pole terminal did while this design was being made.
   - Search the parts that have the least stock at <https://jlcpcb.com/parts>: MMA8452QR1 `C11360` (about 2,800 left, and end-of-life at NXP), VN7140ASTR `C443994`, DG301-5.0-02P `C5371917`, LM74502 `C3236215`, ESP32-C3-WROOM-02-N4 `C2934560`.
   - While you're there, check that every part's page still says **PCBA Type: Economic and Standard**. All 31 did on 2026-12-27.
   - If one is out, step 3 will flag it as a shortage. Stop there and fix the design rather than leave a part off. U1, Q1, U3 and F1 are safety parts.
2. **Optional re-check in KiCad 10.**
   - Open `MotorcycleBLC.kicad_pro`.
   - Run ERC: expect 0 errors and 0 warnings.
   - Run DRC with *Test for parity between PCB and schematic* ticked: expect 0 violations and 0 unconnected items.
   - If you change anything, regenerate the files (see the end of this guide).

## 1. Upload the Gerbers and set the PCB options

Go to <https://jlcpcb.com>, click **Order now**, then **Add gerber file**, and pick `AEGIS_rev3_gerbers.zip`. The viewer should show a 77.05 × 62.05 mm two-layer board.

Set the board options. The cheapest choices are shown; anything not listed can stay at its default.

| Option | Setting |
|---|---|
| Base material | FR-4 |
| Layers | 2 |
| Dimensions | 77.05 × 62.05 mm (auto-detected) |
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
| PCBA type | **Economic.** Rev 3 was redesigned for it: the ESP32-C3-WROOM-02 module, the MMA8452Q and the HRO TYPE-C-31-M-12 replace the three rev 2 parts that forced Standard. If JLC still forces Standard, note which part it names and check that part's page |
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
- **Every line is matched and ticked.** You should see 31 BOM lines and 67 placements. R16 is deliberately absent: it is do-not-populate.
- **No line says "shortage" or "not enough stock".** If one does, stop and swap the part rather than leave it off.
- **A few lines show "Extended part"**, about 14 of them. Each costs a ~$3 loading fee per order. That's expected and already in the cost estimate.
- **The MPN matches the Comment column**, for example AO4882 → `C477943` and VN7140ASTR → `C443994`.
- **A "parts not in the BOM" warning** for the test points (TP1–TP9), mounting holes (H1–H4) and the logo is fine. They aren't components.

**THT note.** J5 and J6 (the Degson screw terminals) are through-hole; JLC lists them for hand soldering. If the hand-soldering charge looks high, or if the Economic option refuses through-hole parts, untick J5/J6 and solder them yourself. They're two easy 5 mm-pitch parts. The USB-C shell legs are soldered with the SMT parts (pin-in-paste) and need nothing from you.

Click **NEXT**.

## 4. Check the placement preview

JLC draws its part models over the board. Zoom in and check:

| Part | Check |
|---|---|
| U2 (ESP32-C3-WROOM-02) | Antenna end at the right-hand board edge, over the copper keep-out; pin 1 (3V3) at the top right, next to C5 |
| U1 (VN7140AS), Q1 (AO4882) | SOIC-8 pin-1 dot matches the silkscreen dot |
| U3 (LM74502, SOT-23-8), U4, U5, U6, U7 | Pin-1 marker matches the silkscreen triangle or dot |
| U8 (MMA8452Q, QFN-16) | Pin-1 dot at the top left, next to the silkscreen dot |
| D1, D2 (LEDs) | Cathode mark on the same side as the silkscreen bar |
| D3, D4 (SMBJ20CA) | Bidirectional, so either way is electrically OK, but the body should sit on its pads |
| J2 (USB-C) | Shell flush with the board edge, pins over their pads |
| SW1, SW2, L1, F1, J5/J6 | Body centred on the pads |

The rotations in the CPL file were already corrected against JLC's models. The table in `../../DESIGN_REVIEW_JLCPCB.md` §0.4 lists them. If anything still looks rotated, tell the engineer in the order notes, e.g. "U3 pin 1 should be at the silkscreen dot". With **Confirm parts placement** on, they will also send a confirmation to approve before soldering.

Click **NEXT**.

## 5. Quote, customs and checkout

1. **Product description.** Choose something like *Research / Education / DIY → Consumer electronics → Automotive lighting controller*. This is used for customs (HS code).
2. **Check the quote.** Rev 2 on Standard assembly was quoted $174.82 for 5 boards. For rev 3 on Economic, my estimate from JLC's live part prices is about **$120 for 5** (about $24 each), before shipping and tax. It's an estimate; JLC's quote is the real number.
3. **Save to cart**, then pay. The cheapest shipping is usually Global Standard Direct Line; DHL or FedEx is faster.
4. **Watch for emails.** JLC may send a **DFM question** (often about the USB connector's shell legs or locating holes) and the **placement confirmation**. Approve the placement within the deadline, or the order waits.

## 6. When the boards arrive

1. **Inspect** U1, Q1, U3 and the USB connector for bridges.
2. **Measure the 3.3 V rail on USB power.** Plug in USB-C only and check the 3.3 V test point is 3.3 V. The lamp output cannot switch on without 12 V on VIN.
3. **Flash the firmware** over the same USB-C port. See `../../firmware/README.md`:
   ```
   cd firmware
   pio run -t upload        # if it won't connect: hold BOOT (SW1, IO9), tap RESET (SW2), release BOOT
   pio device monitor       # type: status
   ```
4. **Bench test with a 12 V supply and an LED lamp** (current-limited, about 1 A):
   - Type `test 2` on the console. The lamp should light for 2 s.
   - Type `status`. It should show the lamp current and a brake-wire voltage near 12 V while the lamp is on.
   - Put a scope on `LAMP_EN` (IO10) at power-up to check it stays low.
5. **Protect the board before fitting it to the bike.** Brush on conformal coating (acrylic or silicone), keeping it off the USB-C connector and the two buttons. Mount it in the case, then do the first-ride calibration described in the firmware README.

## Regenerating the files after a design change

From `MotorcycleBLC/`, with KiCad 10:

```
kicad-cli pcb drc --schematic-parity --severity-all MotorcycleBLC.kicad_pcb
kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o Gerbers/ MotorcycleBLC.kicad_pcb
kicad-cli pcb export drill --excellon-separate-th --excellon-units mm --generate-map --map-format gerberx2 -o Gerbers/ MotorcycleBLC.kicad_pcb
```

Zip every file in `Gerbers/` except `*-drl_map.gbr` and `AEGIS-Rev1-1.zip` into `jlcpcb/AEGIS_rev3_gerbers.zip`.

The BOM and CPL were generated with JLC-specific rotation and centroid corrections, so a plain KiCad position export is **not** a drop-in replacement:
- J2's centroid is offset by 1.58 mm to match JLC's model.
- Several SOT and SOIC parts are rotated.

If parts move, regenerate the CPL with the same corrections, or let the JLC engineer fix it at step 4.
