# AEGIS enclosure (first draft)

A gasketed, 3D-printable case for the rev 3 board. It has a sealed cable gland for the three bike wires, light pipes for the two LEDs, and a flat floor for mounting with 3M adhesive.

All parts are generated in SolidWorks 2025 by `src/AegisEnclosure.cs`; the dimensions are constants at the top of that file. The build:
- checks the volume every cut removes against the volume calculated for it;
- assembles everything around the real board, using the STEP exported from KiCad;
- runs SolidWorks interference detection. The current result is **0 interferences**.

![closed](img/iso.png) ![open](img/iso_open.png)

## Files

| File | What it is |
|---|---|
| `AEGIS_Enclosure.SLDASM` | Assembly: base, PCBA, gasket, lid, 2 light pipes. Every part is modelled in board coordinates, so the components are simply fixed in place with no mates |
| `AEGIS_Base.SLDPRT` | Tub with PCB standoffs, gasket groove, lid-screw bosses and M12 gland hole; flat floor for adhesive mounting |
| `AEGIS_Lid.SLDPRT` | Flat 3 mm lid with light-pipe holes and tubes |
| `AEGIS_Gasket.SLDPRT` | The 1.5 mm cord, drawn compressed in its groove. For reference only; it is not printed |
| `AEGIS_LightPipe.SLDPRT` | 3 mm rod with a 4.5 mm head |
| `AEGIS_PCBA.SLDPRT` | The board as one multibody part, converted from KiCad's STEP |
| `export/*.STL`, `export/*.step` | Print and exchange files, in millimetres |

**Coordinates:** the origin is the board centre and Z=0 is the board's bottom face. +Z is up out of the board, and the terminal-block/USB edge is −X. SolidWorks' **Front** view therefore looks straight down on the board.

## Key dimensions

- **Outside size:** 100 × 73 × 23.6 mm. That grows to 117 × 80 mm across the corner bosses.
- **Floor:** completely flat, 2.5 mm thick, with no holes through it. The usable adhesive area is 100 × 73 mm, minus the rounded corners.
- **Cavity:** 1–2 mm clear of the board on three sides. There's a **12 mm wiring bay** in front of the terminal blocks and USB-C connector.
- **Board support:** 4 standoffs, 5 mm tall. They put the PCB 5 mm above a 2.5 mm floor, which clears the 2.7 mm through-hole pins underneath.
- **Lid clearance:** 1.5 mm above the terminal blocks, the tallest part at 11.6 mm.
- **Antenna:** 2.2 mm of plastic wall past the ESP32 antenna, with no metal near it. The brass inserts are more than 25 mm away.
- **Seal:** 1.5 mm silicone cord in a 2.0 × 1.15 mm groove. That's 23 % compression and 77 % groove fill, inside the usual O-ring ranges. The lid is flat, so the gasket stays seated when the lid is removed.

## Hardware

| Qty | Part | Use |
|---|---|---|
| 8 | M3 brass heat-set insert, Ø4.0 hole, ≤ 5.7 mm long | 4 lid bosses + 4 PCB standoffs |
| 4 | M3 × 8 pan-head screw, stainless | Lid |
| 4 | M3 × 6 pan-head screw | PCB |
| 1 | M12 × 1.5 nylon cable gland, 3.5–6 mm cable, with locknut | The 3-wire harness. It sits between the two terminal blocks, inside the wiring bay |
| ~310 mm | 1.5 mm silicone O-ring cord | Gasket, cut to length; butt-join with cyanoacrylate |
| 2 | 3 mm clear acrylic or PC rod, 12.9 mm long | Light pipes. You can print `AEGIS_LightPipe.STL` in clear PETG instead, but it's dimmer |
| — | 3M VHB tape (e.g. 5952) or Dual Lock (e.g. SJ3560) | Mounting to the bike. Dual Lock lets the case come off for servicing |

## Printing

- **Material:** ASA, or PETG if the case sits out of direct sun. Don't use PLA: it softens in a hot, parked bike.
- **Settings:** 0.2 mm layers, 4 perimeters, 30 % infill.
- **Base:** print open side up. It needs no supports; the gland hole is a 12.5 mm round hole in a vertical wall and bridges fine.
- **Lid:** print top side down. The STLs keep their assembly coordinates, so in the slicer, flip the lid and drop every part to the bed.
- **Inserts:** set the heat-set inserts flush. Seat the light pipes from the top and seal them with a drop of UV glue or silicone.

## Assembly

1. Press in the 8 inserts.
2. Fit the gland and its locknut.
3. Pass the harness through the gland and land the wires on J5/J6, then screw down the PCB.
4. Lay the cord in the groove and fit the lid.
5. Tighten the gland last.

## Decisions and open items

- **USB-C, BOOT and RESET are reachable only with the lid off.** This is deliberate, so riders can't reach them.
- **Condensation:** not addressed for now. The case is fully sealed, with no vent.
- **Mounting:** 3M adhesive on the flat floor. Clean both surfaces with isopropyl alcohol first. VHB reaches full strength after about 72 h.
- **USB-C model:** KiCad's STEP export leaves out J2, because its 3D model is a mesh. The connector is 3.2 mm tall and has nothing near it but the empty wiring bay.
- **First print:** do a test print. Check the gland's thread length against the 4.5 mm wall, and that the cord's compression feels right.

## Rebuilding

`./build.sh` re-exports the board STEP from KiCad and rebuilds everything. `./build.sh nopcba` keeps the current board model and rebuilds the enclosure in about a minute. SolidWorks is started if it isn't already running. Close the enclosure files in SolidWorks before you rebuild.
