# AEGIS enclosure (first draft)

A gasketed, 3D-printable case for the rev 4 board (52 × 38 mm). It has a sealed cable gland for the three bike wires, light pipes for the two LEDs, and a flat floor for mounting with 3M adhesive.

All parts are generated in SolidWorks 2025 by `src/AegisEnclosure.cs`; the dimensions are constants at the top of that file. The build:
- checks the volume every cut removes against the volume calculated for it;
- assembles everything around the real board, using the STEP exported from KiCad;
- runs SolidWorks interference detection. The current result is **0 interferences**.

![closed](img/iso.png) ![open](img/iso_open.png)

## Files

| File | What it is |
|---|---|
| `AEGIS_Enclosure.SLDASM` | Assembly: base, PCBA, gasket, lid, 2 light pipes. Every part is modelled in board coordinates, so the components are simply fixed in place with no mates |
| `AEGIS_Base.SLDPRT` | Tub with 2 PCB standoffs, gasket groove, lid-screw bosses and M12 gland hole; flat floor for adhesive mounting |
| `AEGIS_Lid.SLDPRT` | Flat 3 mm lid with light-pipe holes and tubes |
| `AEGIS_Gasket.SLDPRT` | The 1.5 mm cord, drawn compressed in its groove. For reference only; it is not printed |
| `AEGIS_LightPipe.SLDPRT` | 3 mm rod with a 4.5 mm head |
| `AEGIS_PCBA.SLDPRT` | The board as one multibody part, converted from KiCad's STEP |
| `export/*.STL`, `export/*.step` | Print and exchange files, in millimetres |

**Coordinates:** the origin is the board centre and Z=0 is the board's bottom face. +Z is up out of the board, and the harness-pad/USB edge is −X. SolidWorks' **Front** view therefore looks straight down on the board.

## Key dimensions

- **Outside size:** 75.5 × 50 × 23.6 mm (rev 3: 100 × 73). That grows to 83 × 57.4 mm across the corner bosses.
- **Floor:** completely flat, 2.5 mm thick, with no holes through it. The usable adhesive area is 75.5 × 50 mm, minus the rounded corners.
- **Cavity:** 1.5–2 mm clear of the board on three sides. There's a **12.5 mm wiring bay** in front of the J1 harness pads and the USB-C connector.
- **Board support:** 2 standoffs at the board's M2 holes, 5 mm tall. They put the PCB 5 mm above a 2.5 mm floor, which leaves room for the soldered wire ends poking through J1.
- **Height:** set by the M12 gland's locknut (17.3 mm across corners), not by the board. The tallest part on the board is the ESP32 module at 3.2 mm.
- **Antenna:** 2 mm of plastic wall past the ESP32 antenna, with no metal near it. The nearest brass insert is about 16 mm from the antenna, at the lid-screw corner bosses.
- **Seal:** 1.5 mm silicone cord in a 2.0 × 1.15 mm groove. That's 23 % compression and 77 % groove fill, inside the usual O-ring ranges. The lid is flat, so the gasket stays seated when the lid is removed.

## Hardware

| Qty | Part | Use |
|---|---|---|
| 4 | M3 brass heat-set insert, Ø4.0 hole, ≤ 5.7 mm long | Lid bosses |
| 2 | M2 brass heat-set insert, Ø3.2 hole, ≤ 4 mm long | PCB standoffs |
| 4 | M3 × 8 pan-head screw, stainless | Lid |
| 2 | M2 × 5 pan-head screw | PCB |
| 1 | M12 × 1.5 nylon cable gland, 3.5–6 mm cable, with locknut | The 3-wire harness. It sits level with the J1 pads, inside the wiring bay |
| ~210 mm | 1.5 mm silicone O-ring cord | Gasket, cut to length; butt-join with cyanoacrylate |
| 2 | 3 mm clear acrylic or PC rod, 12.9 mm long | Light pipes. You can print `AEGIS_LightPipe.STL` in clear PETG instead, but it's dimmer |
| — | 3M VHB tape (e.g. 5952) or Dual Lock (e.g. SJ3560) | Mounting to the bike. Dual Lock lets the case come off for servicing |

## Printing

- **Material:** ASA, or PETG if the case sits out of direct sun. Don't use PLA: it softens in a hot, parked bike.
- **Settings:** 0.2 mm layers, 4 perimeters, 30 % infill.
- **Base:** print open side up. It needs no supports; the gland hole is a 12.5 mm round hole in a vertical wall and bridges fine.
- **Lid:** print top side down. The STLs keep their assembly coordinates, so in the slicer, flip the lid and drop every part to the bed.
- **Inserts:** set the heat-set inserts flush. Seat the light pipes from the top and seal them with a drop of UV glue or silicone.

## Assembly

1. Press in the 6 inserts.
2. Fit the gland and its locknut.
3. Pass the harness through the gland and solder the wires to the J1 pads (+12V, GND, BRAKE, as labelled), then screw down the PCB.
4. Lay the cord in the groove and fit the lid.
5. Tighten the gland last.

## Decisions and open items

- **USB-C, BOOT and RESET are reachable only with the lid off.** This is deliberate, so riders can't reach them. The wiring bay is 12.5 mm long, which is shorter than a straight USB-C plug. Use a right-angle (up-angled) USB-C cable, or take out the 2 PCB screws and lift the board.
- **Condensation:** not addressed for now. The case is fully sealed, with no vent.
- **Mounting:** 3M adhesive on the flat floor. Clean both surfaces with isopropyl alcohol first. VHB reaches full strength after about 72 h.
- **USB-C model:** KiCad's STEP export leaves out J2, because its 3D model is a mesh. The connector is 3.2 mm tall and has nothing near it but the empty wiring bay.
- **First print:** do a test print. Check the gland's thread length against the 4.5 mm wall, and that the cord's compression feels right.

## Rebuilding

`./build.sh` re-exports the board STEP from KiCad and rebuilds everything. `./build.sh nopcba` keeps the current board model and rebuilds the enclosure in about a minute. SolidWorks is started if it isn't already running. Close the enclosure files in SolidWorks before you rebuild.
