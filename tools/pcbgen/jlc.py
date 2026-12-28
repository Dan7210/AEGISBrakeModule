"""JLCPCB BOM + CPL. Rotation/offset per part found by matching KiCad pads to JLC's EasyEDA footprint for that LCSC part."""
import pcbnew, sys, os, re, math, csv, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from design import P, CAT
PCB, OUTDIR = sys.argv[1], sys.argv[2]
EE = os.path.join(HERE, 'jlc_footprints')   # JLC/EasyEDA footprints (easyeda2kicad), used only to match rotations
EEFP = {'C2934560':'BULETM-SMD_ESPRESSIF_ESP32-C3-WROOM-02-N4-4MB','C55263869':'LGA-12_L2.0-W2.0-P0.50-BL','C165948':'USB-C_SMD-TYPE-C-31-M-12_1',
        'C443994':'SO-8_L4.9-W3.9-P1.27-LS6.0-BL','C96886':'IND-SMD_L4.0-W4.0','C318884':'SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5',
        'C524782':'SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL','C8832':'SMB_L4.6-W3.6-LS5.3-BI','C22452':'SMA_L4.4-W2.8-LS5.4-R-RD',
        'C8598':'SOD-123_L2.7-W1.6-LS3.7-RD-1','C3105':'F1206','C2297':'LED0805-R-RD','C13585':'C1206'}
# The LGA-12 rotation reference is JLC's footprint for ST's LIS2DH12 (C110926): the Tokmas part (C55263869) has no EasyEDA footprint
# but the same package and pin-1 corner (Tokmas datasheet, top view).
def eefile(lcsc, fpid):
    if lcsc in EEFP: return EEFP[lcsc]
    if '0603' in fpid: return 'R0603' if 'Resistor' in fpid else 'C0603'
    return 'C0805'
def eepads(name):
    t = open(os.path.join(EE, name + '.kicad_mod'), encoding='utf8').read()
    out = []
    for m in re.finditer(r'\(pad\s+"?([^"\s]+)"?\s+\S+\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)', t):
        out.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return out
def rot(x, y, deg):          # KiCad screen frame (y down), CCW-positive as displayed
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c
b = pcbnew.LoadBoard(PCB); T = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
rows = []; report = []
for p in P:
    val, fpid, lcsc, mpn, mfr = CAT[p['key']]
    if not lcsc or p['dnp']: continue
    f = fps[p['ref']]
    th = f.GetOrientationDegrees(); fx, fy = T(f.GetPosition().x), T(f.GetPosition().y)
    # KiCad pads in footprint-local frame
    kp = []
    for q in f.Pads():
        if not q.IsOnCopperLayer() or q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue
        lx, ly = rot(T(q.GetPosition().x) - fx, T(q.GetPosition().y) - fy, -th)
        kp.append((q.GetNumber(), lx, ly))
    ep = [e for e in eepads(eefile(lcsc, fpid)) if e[0] not in ('GND',)]
    if p['ref'] == 'U2':                                    # module ground pad: KiCad splits it into a via array, EasyEDA into 7 squares
        ep = [e for e in ep if e[0] != '19']; kp = [k for k in kp if k[0] != '19']
    # EasyEDA pad1 = anode for C2297 (LED) and C22452 (SS54: symbol A=1/K=2, band by pad 2); KiCad pad1 = cathode
    swap = {'1': '2', '2': '1'} if p['key'] in ('LED_G', 'SS54') else {}
    best = None
    for r in (0, 90, 180, 270):
        er = [(swap.get(n, n), *rot(x, y, r)) for n, x, y in ep]
        knum = {}
        for n, x, y in kp: knum.setdefault(n, []).append((x, y))
        pairs = []
        for n, x, y in er:
            if n in knum:
                kx, ky = min(knum[n], key=lambda k: math.hypot(k[0] - x, k[1] - y)); pairs.append(((x, y), (kx, ky)))
        dup = p['key'] == 'SW'   # 1,1,2,2 numbering: match geometrically
        if len(pairs) < 2 or dup:     # unnumbered / duplicate-numbered match (e.g. 4-pad switch): nearest neighbour
            pairs = [((x, y), min(((kx, ky) for _, kx, ky in kp), key=lambda k: math.hypot(k[0] - x, k[1] - y))) for _, x, y in er]
        for it in range(3):
            tx = sum(k[0] - e[0] for e, k in pairs) / len(pairs); ty = sum(k[1] - e[1] for e, k in pairs) / len(pairs)
        err = max(math.hypot(e[0] + tx - k[0], e[1] + ty - k[1]) for e, k in pairs)
        if best is None or err < best[0] - 1e-6: best = (err, r, tx, ty, len(pairs))
    err, r, tx, ty, npair = best
    bx, by = rot(tx, ty, th); X, Y = fx + bx, fy + by
    R = (th + r) % 360
    layer = 'Top' if f.GetLayer() == pcbnew.F_Cu else 'Bottom'
    rows.append(dict(ref=p['ref'], val=val, fp=fpid.split(':')[1], lcsc=lcsc, x=X, y=-Y, rot=R, layer=layer))
    report.append('%-4s %-9s kicad_rot=%6.1f jlc_rot=%6.1f corr=%3d offset=(%.2f,%.2f) residual=%.3f pads=%d' % (p['ref'], lcsc, th, R, r, tx, ty, err, npair))
os.makedirs(OUTDIR, exist_ok=True)
with open(os.path.join(OUTDIR, 'AEGIS_CPL_JLCPCB.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for r_ in sorted(rows, key=lambda r_: (r_['ref'][0], int(re.sub(r'\D', '', r_['ref']) or 0))):
        w.writerow([r_['ref'], '%.4fmm' % r_['x'], '%.4fmm' % r_['y'], r_['layer'], '%.1f' % r_['rot']])
groups = {}
for r_ in rows: groups.setdefault((r_['val'], r_['fp'], r_['lcsc']), []).append(r_['ref'])
with open(os.path.join(OUTDIR, 'AEGIS_BOM_JLCPCB.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (v, fp, l), refs in sorted(groups.items(), key=lambda g: g[1][0]):
        refs.sort(key=lambda s: (s[0], int(re.sub(r'\D', '', s) or 0))); w.writerow([v, ','.join(refs), fp, l])
open(os.path.join(HERE, 'cpl_report.txt'), 'w').write('\n'.join(report))
print('\n'.join(report)); print('BOM lines', len(groups), 'placements', len(rows))
