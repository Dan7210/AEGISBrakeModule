// AEGIS enclosure generator for SolidWorks 2025 (API via COM).
//
// Builds the base, lid, gasket and light pipe as parametric SolidWorks parts, converts the KiCad board STEP to a part,
// assembles everything, runs interference detection, and exports STL/STEP for printing.
//
// Coordinates (mm) are the board's: origin at the PCB centre, X right (USB/terminal-block edge is -X, antenna edge
// is +X), Y up as in the KiCad top view (KiCad (86, 79) mm is the origin), Z up with Z=0 the PCB's bottom face. Every part is modelled in place, so the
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
    // board (from MotorcycleBLC.kicad_pcb, rev 4): 52 x 38, R2 corners, 1.6 thick, M2 holes H1, H2
    static readonly double[,] HOLES = { { -23.0, -4.0 }, { 3.8, -16.5 } };
    static readonly double[,] LEDS = { { 2.8, -3.6 }, { 2.8, 2.4 } };        // D1 (lamp driven), D2 (3.3 V power)
    const double LED_TOP = 2.7;                                               // top of the 0805 LEDs

    // cavity: 1.5-2 mm around the board, plus a 12.5 mm wiring bay in front of the harness pads and USB-C (-X edge)
    const double CX0 = -38.5, CX1 = 28.0, CY0 = -20.5, CY1 = 20.5, CR = 3.0;
    const double WALL = 4.5;                     // holds the gasket groove with 1.25 mm of wall each side
    const double Z_BOT = -7.5, Z_FLOOR = -5.0;   // 2.5 mm floor; 5 mm under the PCB clears the soldered harness wire ends
    const double Z_RIM = 13.1;                   // set by the M12 gland locknut (17.3 mm across corners, centred at Z = 4)
    const double LID_T = 3.0;
    const double Z_TOP = Z_RIM + LID_T;

    // gasket: 1.5 mm silicone cord in a 2.0 x 1.15 mm groove (23 % compression, 77 % fill)
    const double GROOVE_IN = 1.25, GROOVE_OUT = 3.25, GROOVE_D = 1.15;
    const double CORD = 1.5;

    // M3 heat-set inserts (4.0 mm hole) in the corner bosses (lid screws); M2 inserts (3.2 mm hole) in the PCB standoffs
    const double INSERT_D = 4.0, LID_INSERT_DEPTH = 7.0, PCB_INSERT_D = 3.2, PCB_INSERT_DEPTH = 4.0;
    const double BOSS_R = 4.5, BOSS_OFFSET = 9.5;   // corner boss hole: 9.5 mm from the cavity corner-arc centre
    const double STANDOFF_R = 2.9;               // inside the board's 2.95 mm keep-out ring around each M2 hole
    const double SCREW_CLR = 3.4;

    // cable gland M12x1.5 (3.5-6 mm cable) through the -X wall, level with the J1 harness pads
    // no mounting features: the flat floor is stuck down with 3M VHB / Dual Lock
    const double GLAND_HOLE = 12.5, GLAND_Y = 10.0, GLAND_Z = 4.0;


    // light pipes: 3 mm clear rod with a 4.5 x 1 mm head, seated in a counterbore, held by a 6 mm tube under the lid
    const double PIPE_D = 3.0, PIPE_HOLE = 3.1, PIPE_HEAD_D = 4.5, PIPE_HEAD_T = 1.0, PIPE_CB_D = 4.6;
    const double PIPE_GAP = 0.5, PIPE_TUBE_D = 5.6, PIPE_TUBE_L = 4.0;   // LEDs are 6 mm apart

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
        Sketch("Front Plane"); for (int i = 0; i < 2; i++) Circle(XY(LEDS[i, 0], LEDS[i, 1]), PIPE_TUBE_D);
        Boss("Light pipe tubes", Z_RIM, PIPE_TUBE_L, down: true);
        var b = Box(); Check("tubes hang below the lid", b[2], Z_RIM - PIPE_TUBE_L); Check("lid top", b[5], Z_TOP);

        Cut("Screw holes", "Front Plane", () => { for (int i = 0; i < 4; i++) Circle(XY(CH[i, 0], CH[i, 1]), SCREW_CLR); },
            THRU, 0, 0, 4 * CircA(SCREW_CLR) * LID_T, both: true);
        Cut("Light pipe holes", "Front Plane", () => { for (int i = 0; i < 2; i++) Circle(XY(LEDS[i, 0], LEDS[i, 1]), PIPE_HOLE); },
            THRU, 0, 0, 2 * CircA(PIPE_HOLE) * (LID_T + PIPE_TUBE_L), both: true);
        Cut("Light pipe counterbores", "Front Plane", () => { for (int i = 0; i < 2; i++) Circle(XY(LEDS[i, 0], LEDS[i, 1]), PIPE_CB_D); },
            BLIND, PIPE_HEAD_T, Z_TOP, 2 * (CircA(PIPE_CB_D) - CircA(PIPE_HOLE)) * PIPE_HEAD_T);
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
        SavePart("AEGIS_Gasket", false);
        double len = 2 * (CX1 - CX0 + CY1 - CY0) - 8 * (CR + mid) + 2 * Math.PI * (CR + mid);
        Console.WriteLine(string.Format("  cord length {0:F0} mm", len));
    }

    static void BuildLightPipe()
    {
        Console.WriteLine("light pipe (modelled at X=Y=0, placed over D1 and D2 in the assembly)");
        NewPart();
        double z0 = LED_TOP + PIPE_GAP, zh = Z_TOP - PIPE_HEAD_T;
        Sketch("Front Plane"); Circle(XY(0, 0), PIPE_D); Boss("Rod", z0, zh - z0);
        Sketch("Front Plane"); Circle(XY(0, 0), PIPE_HEAD_D); Boss("Head", zh, PIPE_HEAD_T);
        SetMaterial("PC High Viscosity");
        SavePart("AEGIS_LightPipe", true);
        Console.WriteLine(string.Format("  rod {0:F1} mm + head {1:F1} mm = {2:F1} mm long", zh - z0, PIPE_HEAD_T, Z_TOP - z0));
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
        string[] parts = { "AEGIS_Base", "AEGIS_PCBA", "AEGIS_Gasket", "AEGIS_Lid", "AEGIS_LightPipe" };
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
            BuildBase(); BuildLid(); BuildGasket(); BuildLightPipe();
            BuildAssembly();
        }
        catch (Exception ex) { Console.WriteLine("ERROR " + ex.Message); return 2; }
        return System.Environment.ExitCode;
    }
}
