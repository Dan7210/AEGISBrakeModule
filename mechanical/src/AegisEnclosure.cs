// AEGIS enclosure generator for SolidWorks 2025 (API via COM).
//
// Builds the base, lid, gasket and light pipe as parametric SolidWorks parts, converts the KiCad board STEP to a part,
// assembles everything, runs interference detection, and exports STL/STEP for printing.
//
// Coordinates (mm) are the board's: origin at the PCB centre, X right (harness-pad/USB-C edge is -X), Y up as in the
// KiCad top view (KiCad (80, 75) mm is the origin), Z up with Z=0 the PCB's bottom face. Every part is modelled in place, so the
// assembly needs no mates: each component is inserted at the origin and fixed.
//
// Every cut is checked: the volume it removes must match the volume computed from its sketch, otherwise the cut is
// retried in the opposite direction and the build fails if that does not match either.
//
// Usage: AegisEnclosure.exe <mechanical dir>     (the dir must contain AEGIS_PCBA.step, exported by build.sh)
using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

static class G
{
    // ------------------------------------------------------------------ design parameters (mm)
    // board (from MotorcycleBLC.kicad_pcb, rev 5): 40 x 30, R2 corners, 1.6 thick, M2 holes H1 (97, 64.2), H2 (63, 76.4)
    static readonly double[,] HOLES = { { 17.0, 10.8 }, { -17.0, -1.4 } };
    static readonly double[,] LEDS = { { 17.6, -8.0 }, { 17.6, -12.0 } };    // D1 (lamp driven) at (97.6, 83), D2 (3.3 V power) at (97.6, 87)
    const double LED_TOP = 2.7;                                               // top of the 0805 LEDs (2.4), with margin

    // cavity: 1.5-2.5 mm around the board, plus a 12.5 mm wiring bay in front of the harness pads and USB-C (-X edge)
    const double CX0 = -32.5, CX1 = 22.0, CY0 = -16.5, CY1 = 17.5, CR = 3.0;
    const double WALL = 4.5;                     // holds the gasket groove with 1.25 mm of wall each side
    const double Z_BOT = -7.5, Z_FLOOR = -5.0;   // 2.5 mm floor; 5 mm under the PCB clears the soldered harness wire ends
    const double Z_RIM = 13.1;                   // set by the M12 gland locknut (17.3 mm across corners, centred at Z = 4)
    const double LID_T = 3.0;
    const double Z_TOP = Z_RIM + LID_T;

    // gasket: 1.5 mm silicone cord in a 2.0 x 1.15 mm groove (23 % compression, 77 % fill)
    const double GROOVE_IN = 1.25, GROOVE_OUT = 3.25, GROOVE_D = 1.15;
    const double CORD = 1.5;

    // M3 heat-set inserts (4.0 mm hole) in the corner bosses (lid screws); the PCB standoffs take M2 self-tapping screws
    // (1.7 mm pilot): H2 sits 3.3 mm from a USB-C shell leg, too close for an insert's thicker standoff
    const double INSERT_D = 4.0, LID_INSERT_DEPTH = 7.0, PCB_INSERT_D = 1.7, PCB_INSERT_DEPTH = 4.5;
    const double BOSS_R = 4.5, BOSS_OFFSET = 9.5;   // corner boss hole: 9.5 mm from the cavity corner-arc centre
    const double STANDOFF_R = 2.3;               // clears the J2 shell leg (3.3 mm) and the J1.3 pad (4.2 mm) beside H2
    const double SCREW_CLR = 3.4;

    // cable gland M12x1.5 (3.5-6 mm cable) through the -X wall, level with the J1 harness pads
    // no mounting features: the flat floor is stuck down with 3M VHB / Dual Lock
    const double GLAND_HOLE = 12.5, GLAND_Y = 7.0, GLAND_Z = 4.0;     // level with the J1 pads (Y 2.8..12.4); the locknut clears the cavity's corner radius


    // light pipes: plain 3 mm clear rods, flush with the lid top and glued in, guided by a tube under the lid. The LEDs
    // are only 4 mm apart, too close for headed pipes, so the two tubes are one obround boss
    const double PIPE_D = 3.0, PIPE_HOLE = 3.1;
    const double PIPE_GAP = 0.5, PIPE_TUBE_W = 5.6, PIPE_TUBE_L = 4.0;

    // gland body, outside the -X wall (generic M12x1.5 nylon gland): hex flange, dome cap, nose; locknut inside
    const double GLAND_THREAD_D = 11.9, NUT_BORE = 12.0, GLAND_AF = 15.0, GLAND_HEX_T = 4.0, GLAND_CAP_D = 14.5, GLAND_CAP_L = 8.0;
    const double GLAND_NOSE_D = 9.5, GLAND_NOSE_L = 3.0, NUT_T = 3.0;
    // three 18 AWG automotive wires (2.2 mm over the insulation, 1.0 mm core) through a 3-hole seal insert, to the J1 pads
    const double WIRE_D = 2.2, CORE_D = 1.0, SEAL_HOLE = 2.4, WIRE_OUT = 25.0, WIRE_TURN_X = -25.0;
    const double PAD_X = -17.6, PAD_TOP = 1.6, STRIP = 1.0;            // insulation stops 1 mm above the pad
    // name, J1 pad Y, offset in the seal (dy, dz)
    static readonly object[,] WIRES = { { "12V", 12.4, 1.4, -0.8 }, { "GND", 7.6, 0.6, 1.5 }, { "BRAKE", 2.8, -1.4, -0.8 } };
    // screws: M3 x 8 pan head (lid, into the inserts) and M2 x 6 self-tapping pan head (PCB, into the standoff pilots)
    const double M3_HEAD_D = 5.5, M3_HEAD_H = 2.4, M3_SHANK = 2.9, M3_LEN = 8.0, INSERT_OD = 3.98, INSERT_ID = 3.0, INSERT_L = 5.7;
    const double M2_HEAD_D = 3.8, M2_HEAD_H = 1.6, M2_SHANK = 1.6, M2_LEN = 6.0;

    // ------------------------------------------------------------------ derived
    static double OX0 { get { return CX0 - WALL; } } static double OX1 { get { return CX1 + WALL; } }
    static double OY0 { get { return CY0 - WALL; } } static double OY1 { get { return CY1 + WALL; } }
    static double OR { get { return CR + WALL; } }
    static double[,] CornerHoles()
    {
        double d = BOSS_OFFSET / Math.Sqrt(2), ax0 = CX0 + CR, ax1 = CX1 - CR, ay0 = CY0 + CR, ay1 = CY1 - CR;
        return new double[,] { { ax0 - d, ay0 - d }, { ax1 + d, ay0 - d }, { ax1 + d, ay1 + d }, { ax0 - d, ay1 + d } };
    }

    // ------------------------------------------------------------------ SolidWorks plumbing
    const double MM = 0.001;
    static SldWorks sw; static ModelDoc2 m; static MathUtility mu; static MathTransform xf;

    static void NewPart()
    {
        string tpl = sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplatePart);
        m = (ModelDoc2)sw.NewDocument(tpl, 0, 0, 0);
        if (m == null) throw new Exception("could not create a part");
        m.Extension.SetUserPreferenceInteger((int)swUserPreferenceIntegerValue_e.swUnitSystem, 0, (int)swUnitSystem_e.swUnitSystem_MMGS);
        m.SketchManager.AddToDB = true;
        m.SketchManager.DisplayWhenAdded = false;
    }

    static void Sketch(string plane)
    {
        m.ClearSelection2(true);
        if (!m.Extension.SelectByID2(plane, "PLANE", 0, 0, 0, false, 0, null, 0)) throw new Exception("no plane " + plane);
        m.SketchManager.InsertSketch(true);
        xf = (MathTransform)((Sketch)m.SketchManager.ActiveSketch).ModelToSketchTransform;
    }
    static double[] T(double[] p)
    {
        var q = (MathPoint)((MathPoint)mu.CreatePoint(new[] { p[0] * MM, p[1] * MM, p[2] * MM })).MultiplyTransform(xf);
        return (double[])q.ArrayData;
    }
    // front-plane (XY) and right-plane (YZ) points in model mm
    static double[] XY(double x, double y) { return new[] { x, y, 0.0 }; }
    static double[] YZ(double y, double z) { return new[] { 0.0, y, z }; }
    static double[] XZ(double x, double z) { return new[] { x, 0.0, z }; }
    // regular hexagon on the Right plane (YZ), corners at +/-Z
    static void HexYZ(double y, double z, double af)
    {
        double r = af / Math.Sqrt(3);
        for (int i = 0; i < 6; i++)
        {
            double a0 = Math.PI / 2 + i * Math.PI / 3, a1 = a0 + Math.PI / 3;
            Line(YZ(y + r * Math.Cos(a0), z + r * Math.Sin(a0)), YZ(y + r * Math.Cos(a1), z + r * Math.Sin(a1)));
        }
    }
    static void Rect(double x0, double y0, double x1, double y1)
    {
        Line(XY(x0, y0), XY(x1, y0)); Line(XY(x1, y0), XY(x1, y1)); Line(XY(x1, y1), XY(x0, y1)); Line(XY(x0, y1), XY(x0, y0));
    }
    // a straight rod between two points on one axis (the plane normal: Front = Z, Top = Y, Right = X)
    static void Rod(string name, string plane, double[] centre, double a0, double a1, double d)
    {
        Sketch(plane); Circle(centre, d);
        Boss(name, Math.Min(a0, a1), Math.Abs(a1 - a0));
    }
    static void CheckBox(string what, double[] want, double tol = 0.05)
    {
        var b = Box();
        for (int i = 0; i < 6; i++)
            if (Math.Abs(b[i] - want[i]) > tol)
                throw new Exception(string.Format("{0}: box [{1}] != [{2}]", what, string.Join(", ", b), string.Join(", ", want)));
    }

    static void Line(double[] a, double[] b) { a = T(a); b = T(b); m.SketchManager.CreateLine(a[0], a[1], 0, b[0], b[1], 0); }
    static void Arc(double[] s, double[] e, double[] mid)
    {
        s = T(s); e = T(e); mid = T(mid);
        m.SketchManager.Create3PointArc(s[0], s[1], 0, e[0], e[1], 0, mid[0], mid[1], 0);
    }
    static void Circle(double[] c, double d) { c = T(c); m.SketchManager.CreateCircleByRadius(c[0], c[1], 0, d / 2 * MM); }

    // rounded rectangle on the front plane
    static void RRect(double x0, double y0, double x1, double y1, double r)
    {
        double k = r * (1 - Math.Sqrt(0.5));
        Line(XY(x0 + r, y0), XY(x1 - r, y0)); Line(XY(x1, y0 + r), XY(x1, y1 - r));
        Line(XY(x1 - r, y1), XY(x0 + r, y1)); Line(XY(x0, y1 - r), XY(x0, y0 + r));
        Arc(XY(x1 - r, y0), XY(x1, y0 + r), XY(x1 - k, y0 + k)); Arc(XY(x1, y1 - r), XY(x1 - r, y1), XY(x1 - k, y1 - k));
        Arc(XY(x0 + r, y1), XY(x0, y1 - r), XY(x0 + k, y1 - k)); Arc(XY(x0, y0 + r), XY(x0 + r, y0), XY(x0 + k, y0 + k));
    }
    static double RRectArea(double w, double h, double r) { return w * h - (4 - Math.PI) * r * r; }
    // the cavity outline grown by d (rounded rectangle, radius grows with it)
    static void CavityRR(double d) { RRect(CX0 - d, CY0 - d, CX1 + d, CY1 + d, CR + d); }
    static double CavityArea(double d) { return RRectArea(CX1 - CX0 + 2 * d, CY1 - CY0 + 2 * d, CR + d); }
    static double CircA(double d) { return Math.PI * d * d / 4; }

    const int BLIND = (int)swEndConditions_e.swEndCondBlind, THRU = (int)swEndConditions_e.swEndCondThroughAll;

    static double Vol()
    {
        var mp = (MassProperty)m.Extension.CreateMassProperty();
        return mp == null ? 0 : mp.Volume * 1e9;
    }
    static double[] Box()
    {
        var b = (double[])((PartDoc)m).GetPartBox(true);
        for (int i = 0; i < 6; i++) b[i] = Math.Round(b[i] * 1000, 3);
        return b;
    }

    // boss from the plane at offset `start` (along the plane normal), `d` long, upward or downward
    static Feature Boss(string name, double start, double d, bool down = false)
    {
        Feature f = m.FeatureManager.FeatureExtrusion3(true, false, down, BLIND, 0, d * MM, 0,
            false, false, false, false, 0, 0, false, false, false, false, true, true, true,
            start == 0 ? 0 : (int)swStartConditions_e.swStartOffset, Math.Abs(start) * MM, start < 0);
        if (f == null) throw new Exception("boss failed: " + name);
        f.Name = name;
        return f;
    }

    // cut with a volume check: `sketch` draws the profile, `expected` is the volume it must remove (mm^3)
    static void Cut(string name, string plane, Action sketch, int end, double d, double start, double expected, bool both = false)
    {
        for (int attempt = 0; attempt < 2; attempt++)
        {
            double v0 = Vol();
            Sketch(plane); sketch();
            Feature f = m.FeatureManager.FeatureCut4(!both, false, attempt == 1, end, end, d * MM, d * MM,
                false, false, false, false, 0, 0, false, false, false, false, false, true, true, true, true, false,
                start == 0 ? 0 : (int)swStartConditions_e.swStartOffset, Math.Abs(start) * MM, start < 0, false);
            double dv = f == null ? 0 : v0 - Vol();
            if (f != null && Math.Abs(dv - expected) <= 0.02 * expected + 0.5)
            {
                f.Name = name;
                Console.WriteLine(string.Format("  {0,-22} removed {1,10:F1} mm3 (expected {2:F1})", name, dv, expected));
                return;
            }
            if (both || attempt == 1)
                throw new Exception(string.Format("cut {0} removed {1:F1} mm3, expected {2:F1}", name, dv, expected));
            // wrong direction: delete the cut and its sketch, try the other way
            if (f == null) m.SketchManager.InsertSketch(true);
            Feature last = (Feature)m.FeatureByPositionReverse(0);
            m.ClearSelection2(true); last.Select2(false, 0);
            m.Extension.DeleteSelection2((int)swDeleteSelectionOptions_e.swDelete_Absorbed);
        }
    }

    static void Check(string what, double got, double want, double tol = 0.01)
    {
        if (Math.Abs(got - want) > tol) throw new Exception(string.Format("{0}: {1} != {2}", what, got, want));
    }

    static void SetMaterial(string mat)
    {
        try { ((PartDoc)m).SetMaterialPropertyName2("", "SOLIDWORKS Materials", mat); } catch { }
    }

    static string outDir;
    static void SavePart(string name, bool stl)
    {
        m.ForceRebuild3(false);
        m.ShowNamedView2("*Isometric", (int)swStandardViews_e.swIsometricView);
        m.ViewZoomtofit2();
        int e = 0, w = 0;
        string p = Path.Combine(outDir, name + ".SLDPRT");
        if (!m.Extension.SaveAs3(p, 0, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref e, ref w))
            throw new Exception("save failed " + p + " err " + e);
        m.Extension.SaveAs3(Path.Combine(outDir, "export", name + ".step"), 0, 1, null, null, ref e, ref w);
        if (stl) m.Extension.SaveAs3(Path.Combine(outDir, "export", name + ".stl"), 0, 1, null, null, ref e, ref w);
        Console.WriteLine(string.Format("  saved {0}: volume {1:F0} mm3, box [{2}]", name, Vol(), string.Join(", ", Box())));
        sw.CloseDoc(m.GetTitle());
    }

    // ------------------------------------------------------------------ parts
    static void BuildBase()
    {
        Console.WriteLine("base");
        NewPart();
        var CH = CornerHoles();

        Sketch("Front Plane"); RRect(OX0, OY0, OX1, OY1, OR);
        Boss("Shell", Z_BOT, Z_RIM - Z_BOT);
        var b = Box(); Check("shell z min", b[2], Z_BOT); Check("shell z max", b[5], Z_RIM);

        Sketch("Front Plane"); for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), 2 * BOSS_R);
        Boss("Corner bosses", Z_BOT, Z_RIM - Z_BOT);

        Cut("Cavity", "Front Plane", () => CavityRR(0), THRU, 0, Z_FLOOR, CavityArea(0) * (Z_RIM - Z_FLOOR));

        int nh = HOLES.GetLength(0);
        Sketch("Front Plane"); for (int i = 0; i < nh; i++) Circle(XY(HOLES[i, 0], HOLES[i, 1]), 2 * STANDOFF_R);
        Boss("PCB standoffs", Z_FLOOR, -Z_FLOOR);
        b = Box(); Check("standoffs stay in the shell", b[5], Z_RIM);

        Cut("PCB inserts", "Front Plane", () => { for (int i = 0; i < nh; i++) Circle(XY(HOLES[i, 0], HOLES[i, 1]), PCB_INSERT_D); },
            BLIND, PCB_INSERT_DEPTH, 0, nh * CircA(PCB_INSERT_D) * PCB_INSERT_DEPTH);   // start at Z=0 (PCB seat), into the standoff

        Cut("Gasket groove", "Front Plane", () => { CavityRR(GROOVE_IN); CavityRR(GROOVE_OUT); }, BLIND, GROOVE_D, Z_RIM,
            (CavityArea(GROOVE_OUT) - CavityArea(GROOVE_IN)) * GROOVE_D);

        Cut("Lid inserts", "Front Plane", () => { for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), INSERT_D); },
            BLIND, LID_INSERT_DEPTH, Z_RIM, 4 * CircA(INSERT_D) * LID_INSERT_DEPTH);

        // gland hole: sketch on the Right plane (YZ), starting inside the cavity and cutting out through the -X wall
        Cut("Cable gland M12", "Right Plane", () => Circle(YZ(GLAND_Y, GLAND_Z), GLAND_HOLE), BLIND, WALL + 3, CX0 + 1.5,
            CircA(GLAND_HOLE) * WALL);

        SetMaterial("ABS");
        SavePart("AEGIS_Base", true);
    }

    static void BuildLid()
    {
        Console.WriteLine("lid");
        NewPart();
        var CH = CornerHoles();
        Sketch("Front Plane"); RRect(OX0, OY0, OX1, OY1, OR);
        Boss("Plate", Z_RIM, LID_T);
        Sketch("Front Plane"); for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), 2 * BOSS_R);
        Boss("Corner bosses", Z_RIM, LID_T);
        double tr = PIPE_TUBE_W / 2, tx = LEDS[0, 0], ty0 = Math.Min(LEDS[0, 1], LEDS[1, 1]), ty1 = Math.Max(LEDS[0, 1], LEDS[1, 1]);
        Sketch("Front Plane"); RRect(tx - tr, ty0 - tr, tx + tr, ty1 + tr, tr - 0.01);
        Boss("Light pipe tube", Z_RIM, PIPE_TUBE_L, down: true);
        var b = Box(); Check("tubes hang below the lid", b[2], Z_RIM - PIPE_TUBE_L); Check("lid top", b[5], Z_TOP);

        Cut("Screw holes", "Front Plane", () => { for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), SCREW_CLR); },
            THRU, 0, 0, 4 * CircA(SCREW_CLR) * LID_T, both: true);
        Cut("Light pipe holes", "Front Plane", () => { for (int i = 0; i < 2; i++) Circle(XY(LEDS[i, 0], LEDS[i, 1]), PIPE_HOLE); },
            THRU, 0, 0, 2 * CircA(PIPE_HOLE) * (LID_T + PIPE_TUBE_L), both: true);
        SetMaterial("ABS");
        SavePart("AEGIS_Lid", true);
    }

    static void BuildGasket()
    {
        Console.WriteLine("gasket (1.5 mm cord, shown compressed in the groove)");
        NewPart();
        double mid = (GROOVE_IN + GROOVE_OUT) / 2, half = CORD / 2;
        Sketch("Front Plane"); CavityRR(mid - half); CavityRR(mid + half);
        Boss("Cord", Z_RIM - GROOVE_D, GROOVE_D);
        SetMaterial("Silicone");
        SavePart("AEGIS_Gasket", true);   // STL too: not printed, but the renders use it
        double len = 2 * (CX1 - CX0 + CY1 - CY0) - 8 * (CR + mid) + 2 * Math.PI * (CR + mid);
        Console.WriteLine(string.Format("  cord length {0:F0} mm", len));
    }

    static void BuildLightPipe()
    {
        Console.WriteLine("light pipe (modelled at X=Y=0, placed over D1 and D2 in the assembly)");
        NewPart();
        double z0 = LED_TOP + PIPE_GAP;
        Sketch("Front Plane"); Circle(XY(0, 0), PIPE_D); Boss("Rod", z0, Z_TOP - z0);
        SetMaterial("PC High Viscosity");
        SavePart("AEGIS_LightPipe", true);
        Console.WriteLine(string.Format("  rod {0:F1} mm long, flush with the lid top", Z_TOP - z0));
    }

    static double GlandOuter() { return CX0 - WALL; }                         // outer face of the -X wall
    static double GlandTip() { return GlandOuter() - GLAND_HEX_T - GLAND_CAP_L - GLAND_NOSE_L; }

    static void BuildGland()
    {
        Console.WriteLine("cable gland (M12 x 1.5, 3-hole seal) and locknut");
        NewPart();
        double xo = GlandOuter(), xi = CX0 + NUT_T;                            // thread runs through the wall and the nut
        Rod("Thread", "Right Plane", YZ(GLAND_Y, GLAND_Z), xo, xi, GLAND_THREAD_D);
        Sketch("Right Plane"); HexYZ(GLAND_Y, GLAND_Z, GLAND_AF);
        Boss("Hex flange", xo - GLAND_HEX_T, GLAND_HEX_T);
        Rod("Dome cap", "Right Plane", YZ(GLAND_Y, GLAND_Z), xo - GLAND_HEX_T, xo - GLAND_HEX_T - GLAND_CAP_L, GLAND_CAP_D);
        Rod("Nose", "Right Plane", YZ(GLAND_Y, GLAND_Z), xo - GLAND_HEX_T - GLAND_CAP_L, GlandTip(), GLAND_NOSE_D);
        double hr = GLAND_AF / Math.Sqrt(3);
        CheckBox("gland", new[] { GlandTip(), GLAND_Y - GLAND_AF / 2, GLAND_Z - hr, xi, GLAND_Y + GLAND_AF / 2, GLAND_Z + hr });
        Cut("Seal holes", "Right Plane", () => { for (int i = 0; i < 3; i++) Circle(YZ(GLAND_Y + (double)WIRES[i, 2], GLAND_Z + (double)WIRES[i, 3]), SEAL_HOLE); },
            THRU, 0, 0, 3 * CircA(SEAL_HOLE) * (xi - GlandTip()), both: true);
        SetMaterial("Nylon 6/10");
        SavePart("AEGIS_Gland", true);

        NewPart();
        Sketch("Right Plane"); HexYZ(GLAND_Y, GLAND_Z, GLAND_AF);
        Boss("Nut", CX0, NUT_T);
        CheckBox("locknut", new[] { CX0, GLAND_Y - GLAND_AF / 2, GLAND_Z - hr, CX0 + NUT_T, GLAND_Y + GLAND_AF / 2, GLAND_Z + hr });
        Cut("Thread bore", "Right Plane", () => Circle(YZ(GLAND_Y, GLAND_Z), NUT_BORE), THRU, 0, 0, CircA(NUT_BORE) * NUT_T, both: true);
        SetMaterial("Nylon 6/10");
        SavePart("AEGIS_GlandNut", true);
    }

    // each wire: out of the gland along -X, back along +X to WIRE_TURN_X, across in Y to its pad row, along X to the pad,
    // then down onto it. Segments overlap by a radius at each bend. The bare cores (through the pads) are a separate part.
    static void BuildWires()
    {
        Console.WriteLine("wires");
        double r = WIRE_D / 2, xs = GlandTip() - WIRE_OUT, zi = PAD_TOP + STRIP;
        for (int i = 0; i < 3; i++)
        {
            string name = (string)WIRES[i, 0];
            double py = (double)WIRES[i, 1], y = GLAND_Y + (double)WIRES[i, 2], z = GLAND_Z + (double)WIRES[i, 3];
            bool turn = Math.Abs(py - y) > 0.01;
            NewPart();
            Rod("Through the gland", "Right Plane", YZ(y, z), xs, (turn ? WIRE_TURN_X : PAD_X) + r, WIRE_D);
            if (turn)
            {
                Rod("Across", "Top Plane", XZ(WIRE_TURN_X, z), y + Math.Sign(y - py) * r, py - Math.Sign(y - py) * r, WIRE_D);
                Rod("To the pad", "Right Plane", YZ(py, z), WIRE_TURN_X - r, PAD_X + r, WIRE_D);
            }
            Rod("Down", "Front Plane", XY(PAD_X, py), zi, z + r, WIRE_D);
            CheckBox("wire " + name, new[] { xs, Math.Min(y, py) - r, Math.Min(zi, z - r), PAD_X + r, Math.Max(y, py) + r, z + r });
            SetMaterial("PVC 0.007 Plasticized");
            SavePart("AEGIS_Wire_" + name, true);
        }
        NewPart();
        for (int i = 0; i < 3; i++)       // each core ends where its insulation starts (the lower wires' horizontal run sits below zi)
            Rod("Core " + WIRES[i, 0], "Front Plane", XY(PAD_X, (double)WIRES[i, 1]), -1.2, Math.Min(zi, GLAND_Z + (double)WIRES[i, 3] - r), CORE_D);
        SetMaterial("Copper");
        SavePart("AEGIS_WireCores", true);
    }

    static void BuildScrews()
    {
        Console.WriteLine("screws and inserts");
        var CH = CornerHoles();
        // lid: M3 x 8 pan head, head on the lid top
        NewPart();
        Sketch("Front Plane"); for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), M3_HEAD_D);
        Boss("Heads", Z_TOP, M3_HEAD_H);
        Sketch("Front Plane"); for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), M3_SHANK);
        Boss("Shanks", Z_TOP, M3_LEN, down: true);
        CrossRecess(CH, 4, Z_TOP + M3_HEAD_H, 3.0, 0.7, 1.2);
        SetMaterial("AISI 304");
        SavePart("AEGIS_LidScrews", true);
        // lid inserts: brass, flush with the rim
        NewPart();
        Sketch("Front Plane"); for (int i = 0; i < 4; i++) { Circle(XY(CH[i, 0], CH[i, 1]), INSERT_OD); Circle(XY(CH[i, 0], CH[i, 1]), INSERT_ID); }
        Boss("Inserts", Z_RIM, INSERT_L, down: true);
        SetMaterial("Brass");
        SavePart("AEGIS_LidInserts", true);
        // PCB: M2 x 6 self-tapping pan head, head on the board's top face
        NewPart();
        int nh = HOLES.GetLength(0);
        Sketch("Front Plane"); for (int i = 0; i < nh; i++) Circle(XY(HOLES[i, 0], HOLES[i, 1]), M2_HEAD_D);
        Boss("Heads", PAD_TOP, M2_HEAD_H);
        Sketch("Front Plane"); for (int i = 0; i < nh; i++) Circle(XY(HOLES[i, 0], HOLES[i, 1]), M2_SHANK);
        Boss("Shanks", PAD_TOP, M2_LEN, down: true);
        CrossRecess(HOLES, nh, PAD_TOP + M2_HEAD_H, 2.2, 0.5, 0.8);
        SetMaterial("AISI 304");
        SavePart("AEGIS_PCBScrews", true);
    }
    // Phillips-style cross in each head: two slots, cut from the head top
    static void CrossRecess(double[,] at, int n, double ztop, double len, double w, double depth)
    {
        Cut("Recess slot X", "Front Plane", () => { for (int i = 0; i < n; i++) Rect(at[i, 0] - len / 2, at[i, 1] - w / 2, at[i, 0] + len / 2, at[i, 1] + w / 2); },
            BLIND, depth, ztop, n * len * w * depth);
        Cut("Recess slot Y", "Front Plane", () => { for (int i = 0; i < n; i++) Rect(at[i, 0] - w / 2, at[i, 1] - len / 2, at[i, 0] + w / 2, at[i, 1] + len / 2); },
            BLIND, depth, ztop, n * (len * w - w * w) * depth);
    }

    // the KiCad STEP opens as an assembly of ~70 parts: save it as one multibody part instead
    static void ConvertPcba()
    {
        Console.WriteLine("PCBA");
        string step = Path.Combine(outDir, "AEGIS_PCBA.step"), part = Path.Combine(outDir, "AEGIS_PCBA.SLDPRT");
        int err = 0, e = 0, w = 0;
        var d = (ImportStepData)sw.GetImportFileData(step);
        var doc = sw.LoadFile4(step, "r", d, ref err);
        if (doc == null) throw new Exception("STEP import failed " + err);
        sw.SetUserPreferenceIntegerValue((int)swUserPreferenceIntegerValue_e.swSaveAssemblyAsPartOptions,
            (int)swSaveAsmAsPartOptions_e.swSaveAsmAsPart_AllComponents);
        bool ok = doc.Extension.SaveAs3(part, 0, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref e, ref w);
        sw.CloseAllDocuments(true);
        if (!ok) throw new Exception("PCBA save as part failed " + e);
        Console.WriteLine("  saved AEGIS_PCBA.SLDPRT");
    }

    static void BuildAssembly()
    {
        Console.WriteLine("assembly");
        int e = 0, w = 0;
        string[] parts = { "AEGIS_Base", "AEGIS_PCBA", "AEGIS_Gasket", "AEGIS_Lid", "AEGIS_LightPipe", "AEGIS_Gland", "AEGIS_GlandNut",
                           "AEGIS_Wire_12V", "AEGIS_Wire_GND", "AEGIS_Wire_BRAKE", "AEGIS_WireCores", "AEGIS_LidScrews", "AEGIS_LidInserts",
                           "AEGIS_PCBScrews" };
        foreach (string p in parts)
            sw.OpenDoc6(Path.Combine(outDir, p + ".SLDPRT"), (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
        string tpl = sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
        m = (ModelDoc2)sw.NewDocument(tpl, 0, 0, 0);
        var a = (AssemblyDoc)m;
        var comps = new List<Component2>();
        foreach (string p in parts)
        {
            int n = p == "AEGIS_LightPipe" ? 2 : 1;
            for (int i = 0; i < n; i++)
            {
                double x = p == "AEGIS_LightPipe" ? LEDS[i, 0] * MM : 0, y = p == "AEGIS_LightPipe" ? LEDS[i, 1] * MM : 0;
                var c = a.AddComponent5(Path.Combine(outDir, p + ".SLDPRT"), 0, "", false, "", x, y, 0);
                if (c == null) throw new Exception("could not add " + p);
                // AddComponent5 places the part's bounding-box centre at (x,y,z): reset to a pure translation instead
                var t = (MathTransform)mu.CreateTransform(new double[] { 1, 0, 0, 0, 1, 0, 0, 0, 1, x, y, 0, 1, 0, 0, 0 });
                c.Transform2 = t;
                comps.Add(c);
            }
        }
        m.ClearSelection2(true);
        foreach (var c in comps) c.Select4(true, null, false);
        a.FixComponent();
        m.ForceRebuild3(false);

        var idm = a.InterferenceDetectionManager;
        idm.TreatCoincidenceAsInterference = false;
        idm.IncludeMultibodyPartInterferences = false;
        idm.TreatSubAssembliesAsComponents = true;
        object[] ints = (object[])idm.GetInterferences();
        int count = ints == null ? 0 : ints.Length;
        Console.WriteLine("  interferences: " + count);
        if (ints != null)
            foreach (object o in ints)
            {
                var it = (IInterference)o; var cs = (object[])it.Components;
                var names = new List<string>(); foreach (object c in cs) names.Add(((Component2)c).Name2);
                Console.WriteLine(string.Format("    {0}: {1:F2} mm3", string.Join(" x ", names), it.Volume * 1e9));
            }
        idm.Done();

        m.ShowNamedView2("*Isometric", (int)swStandardViews_e.swIsometricView);
        m.ViewZoomtofit2();
        string asm = Path.Combine(outDir, "AEGIS_Enclosure.SLDASM");
        if (!m.Extension.SaveAs3(asm, 0, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, null, ref e, ref w))
            throw new Exception("assembly save failed " + e);
        m.Extension.SaveAs3(Path.Combine(outDir, "export", "AEGIS_Enclosure.step"), 0, 1, null, null, ref e, ref w);
        Console.WriteLine("  saved AEGIS_Enclosure.SLDASM");
        if (count > 0) System.Environment.ExitCode = 3;
    }

    static int Main(string[] args)
    {
        outDir = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
        Directory.CreateDirectory(Path.Combine(outDir, "export"));
        try { sw = (SldWorks)Marshal.GetActiveObject("SldWorks.Application"); }
        catch { sw = (SldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application")); }
        sw.Visible = true;
        sw.CloseAllDocuments(true);
        mu = (MathUtility)sw.GetMathUtility();
        sw.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swInputDimValOnCreate, false);
        sw.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swSTLBinaryFormat, true);
        sw.SetUserPreferenceIntegerValue((int)swUserPreferenceIntegerValue_e.swExportStlUnits, (int)swLengthUnit_e.swMM);
        sw.SetUserPreferenceIntegerValue((int)swUserPreferenceIntegerValue_e.swSTLQuality, (int)swSTLQuality_e.swSTLQuality_Fine);
        sw.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swSTLDontTranslateToPositive, true);
        try
        {
            if (args.Length < 2 || args[1] != "nopcba") ConvertPcba();
            BuildBase(); BuildLid(); BuildGasket(); BuildLightPipe(); BuildGland(); BuildWires(); BuildScrews();
            BuildAssembly();
        }
        catch (Exception ex) { Console.WriteLine("ERROR " + ex.Message); return 2; }
        return System.Environment.ExitCode;
    }
}
