# AEGIS enclosure (rev 5)

A gasketed, 3D-printable case for the rev 5 board (40 × 30 mm). It has a sealed cable gland for the three bike wires, light pipes for the two LEDs, and a flat floor for mounting with 3M adhesive.

All parts are generated in SolidWorks 2025 by `src/AegisEnclosure.cs`; the dimensions are constants at the top of that file. The build:
- checks the volume every cut removes against the volume calculated for it;
- assembles everything around the real board, using the STEP exported from KiCad;
- runs SolidWorks interference detection. The current result is **0 interferences**.

![closed](img/iso.png) ![open](img/iso_open.png)

## Files

| File | What it is |
|---|---|
| `AEGIS_Enclosure.SLDASM` | Assembly: base, PCBA, gasket, lid, 2 light pipes, the gland and its nut, the 3 wires, and all the screws and inserts. Every part is modelled in board coordinates, so the components are simply fixed in place with no mates |
| `AEGIS_Base.SLDPRT` | Tub with 2 PCB standoffs, gasket groove, lid-screw bosses and M12 gland hole; flat floor for adhesive mounting |
| `AEGIS_Lid.SLDPRT` | Flat 3 mm lid with two light-pipe holes in one guide tube |
| `AEGIS_Gasket.SLDPRT` | The 1.5 mm cord, drawn compressed in its groove. For reference only; it is not printed |
| `AEGIS_LightPipe.SLDPRT` | Plain 3 mm rod, flush with the lid top |
| `AEGIS_PCBA.SLDPRT` | The board as one multibody part, converted from KiCad's STEP |
| `AEGIS_Gland.SLDPRT`, `AEGIS_GlandNut.SLDPRT` | Generic M12 × 1.5 nylon gland (hex flange, dome cap, 3-hole seal) and its locknut. Reference only, you buy these |
| `AEGIS_Wire_12V/GND/BRAKE.SLDPRT`, `AEGIS_WireCores.SLDPRT` | The three 18 AWG wires: out of the gland, into the wiring bay, and down onto the J1 pads, with the bare cores through the pads |
| `AEGIS_LidScrews.SLDPRT`, `AEGIS_LidInserts.SLDPRT` | 4 M3 × 8 pan-head screws and the 4 brass heat-set inserts in the lid bosses |
| `AEGIS_PCBScrews.SLDPRT` | 2 M2 × 6 self-tapping pan-head screws holding the board to the standoffs |
| `export/*.STL`, `export/*.step` | Print and exchange files, in millimetres |

**Coordinates:** the origin is the board centre and Z=0 is the board's bottom face. +Z is up out of the board, and the harness-pad/USB edge is −X. SolidWorks' **Front** view therefore looks straight down on the board.

## Key dimensions

- **Outside size:** 63.5 × 43 × 23.6 mm (rev 4: 75.5 × 50). That grows to 71 × 50.4 mm across the corner bosses.
- **Floor:** completely flat, 2.5 mm thick, with no holes through it. The usable adhesive area is 63.5 × 43 mm, minus the rounded corners.
- **Cavity:** 1.5–2.5 mm clear of the board on three sides. There's a **12.5 mm wiring bay** in front of the J1 harness pads and the USB-C connector.
- **Board support:** 2 standoffs, Ø4.6 mm and 5 mm tall, at the board's M2 holes. They take M2 self-tapping screws. H2 is 3.3 mm from a USB-C shell leg, too close for the wider standoff a heat-set insert needs. They put the PCB 5 mm above a 2.5 mm floor, which leaves room for the soldered wire ends poking through J1.
- **Height:** set by the M12 gland's locknut (17.3 mm across corners), not by the board. The tallest part on the board is the USB-C connector at 3.2 mm.
- **Seal:** 1.5 mm silicone cord in a 2.0 × 1.15 mm groove. That's 23 % compression and 77 % groove fill, inside the usual O-ring ranges. The lid is flat, so the gasket stays seated when the lid is removed.

## Hardware

| Qty | Part | Use |
|---|---|---|
| 4 | M3 brass heat-set insert, Ø4.0 hole, ≤ 5.7 mm long | Lid bosses |
| 4 | M3 × 8 pan-head screw, stainless | Lid |
| 2 | M2 × 6 self-tapping (plastite) pan-head screw, head ≤ Ø4 mm | PCB, into the Ø1.7 mm standoff pilots |
| 1 | M12 × 1.5 nylon cable gland with locknut and a **3-hole multi-seal insert** (3 × Ø2–2.5 mm) | The three loose wires. It sits level with the J1 pads, inside the wiring bay. If you'd rather use a 3-core sheathed cable, a plain 3.5–6 mm gland works too |
| 3 | 18 AWG TXL or GXL automotive wire (≈ Ø2.2 mm over the insulation or less): red, black, yellow, about 200 mm each | +12V, GND, BRAKE pigtail |
| 1 | Deutsch DT04-3P receptacle + W3P wedgelock + 3 size-16 pin contacts | On the end of the pigtail, about 150 mm outside the gland. Pin 1 red (+12V), 2 black (GND), 3 yellow (BRAKE) |
| 1 | Deutsch DT06-3S plug + W3S wedgelock + 3 size-16 socket contacts | Bike-side harness. The live 12V side gets the sockets, so no bare pins are exposed when unplugged |
| 3 | 18 AWG TXL or GXL wire, red, black, yellow, about 300 mm each | Bike-side harness leads, crimped into the DT06-3S |
| 1 | Sealed inline mini-blade fuse holder + 2 A fuse | Bike-side harness, in the red lead near its free end. The bike's own fuse on that circuit is usually 10–15 A, too big to protect an 18 AWG lead |
| 3 | Solder-seal heat-shrink butt connector, 16–14 AWG (blue), sized for two 18 AWG wires in one end | One per bike wire: the cut wire's two ends plus the harness lead. Shipped with the harness |
| — | Zip ties | Supporting the harness so the plug doesn't hang off the splices |
| — | Potting compound or RTV silicone | Fills the wiring bay over the J1 joints, so vibration can't flex the wires at the pads |
| ~170 mm | 1.5 mm silicone O-ring cord | Gasket, cut to length; butt-join with cyanoacrylate |
| 2 | 3 mm clear acrylic or PC rod, 12.9 mm long | Light pipes, over D1 (LAMP) and D2 (PWR). You can print `AEGIS_LightPipe.STL` in clear PETG instead, but it's dimmer |
| — | 3M VHB tape (e.g. 5952) or Dual Lock (e.g. SJ3560) | Mounting to the bike. Dual Lock lets the case come off for servicing |

## Printing

- **Material:** ASA, or PETG if the case sits out of direct sun. Don't use PLA: it softens in a hot, parked bike.
- **Settings:** 0.2 mm layers, 4 perimeters, 30 % infill.
- **Base:** print open side up. It needs no supports; the gland hole is a 12.5 mm round hole in a vertical wall and bridges fine.
- **Lid:** print top side down. The STLs keep their assembly coordinates, so in the slicer, flip the lid and drop every part to the bed.
- **Inserts:** set the heat-set inserts flush. Push the light pipes in from the top until flush, then seal them with a drop of UV glue or silicone. The LEDs are only 4 mm apart, too close for headed pipes, so the glue is what holds them.

## Assembly

1. Press in the 4 lid inserts.
2. Fit the gland and its locknut.
3. Pass the three wires through the gland and solder them to the J1 pads (+12V, GND, BRAKE, as labelled), then screw down the PCB. Crimp the DT04-3P onto the outside ends.
3a. After bench testing, fill the wiring bay with potting compound or RTV silicone over the J1 joints. Keep it off the USB-C port and BOOT button.
4. Lay the cord in the groove and fit the lid.
5. Tighten the gland last.

## Decisions and open items

- **USB-C and BOOT are reachable only with the lid off.** (Rev 5 has no RESET button.) This is deliberate, so riders can't reach them. The wiring bay is 12.5 mm long, which is shorter than a straight USB-C plug. Use a right-angle (up-angled) USB-C cable, or take out the 2 PCB screws and lift the board.
- **Condensation:** not addressed for now. The case is fully sealed, with no vent.
- **Mounting:** 3M adhesive on the flat floor. Clean both surfaces with isopropyl alcohol first. VHB reaches full strength after about 72 h.
- **USB-C model:** KiCad's STEP export leaves out J2, because its 3D model is a mesh. The connector is 3.2 mm tall and has nothing near it but the empty wiring bay.
- **First print:** do a test print. Check the gland's thread length against the 4.5 mm wall, and that the cord's compression feels right.

## Rebuilding

`./build.sh` re-exports the board STEP from KiCad and rebuilds everything. `./build.sh nopcba` keeps the current board model and rebuilds the enclosure in about a minute. SolidWorks is started if it isn't already running. Close the enclosure files in SolidWorks before you rebuild.
