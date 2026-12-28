"""Place all footprints on the board (run with KiCad's python). Usage: pcbplace.py <stage dir>"""
import sys, os, json
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from design import P, CAT, NOBOM, BOARD, LOGO

ST = sys.argv[1]
PCB = os.path.join(ST, 'MotorcycleBLC.kicad_pcb')
STD = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0') + '/share/kicad/footprints/'
sym_uuids = json.load(open(os.path.join(HERE, 'sym_uuids.json')))
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(PCB)
b.GetDesignSettings().m_CopperEdgeClearance = mm(0.35)   # also exported to the autorouter (JLC rule: 0.3 mm)
# ---- clear old content (keep the logo footprint)
for t in list(b.GetTracks()): b.Delete(t)
for z in list(b.Zones()): b.Delete(z)
for d in list(b.GetDrawings()): b.Delete(d)
# ---- board outline from design.BOARD: rectangle with rounded corners
def edge(shape):
    shape.SetLayer(pcbnew.Edge_Cuts); shape.SetWidth(mm(0.1)); b.Add(shape)
x0, y0, x1, y1, rr = BOARD['x0'], BOARD['y0'], BOARD['x1'], BOARD['y1'], BOARD['r']
for (ax, ay, bx, by) in [(x0 + rr, y0, x1 - rr, y0), (x1, y0 + rr, x1, y1 - rr), (x1 - rr, y1, x0 + rr, y1), (x0, y1 - rr, x0, y0 + rr)]:
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(mm(ax), mm(ay))); s.SetEnd(pcbnew.VECTOR2I(mm(bx), mm(by))); edge(s)
for (cx, cy, sx, sy) in [(x0 + rr, y0 + rr, x0, y0 + rr), (x1 - rr, y0 + rr, x1 - rr, y0), (x1 - rr, y1 - rr, x1, y1 - rr), (x0 + rr, y1 - rr, x0 + rr, y1)]:
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy))); s.SetStart(pcbnew.VECTOR2I(mm(sx), mm(sy)))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T)); edge(s)
logo = None
for f in list(b.GetFootprints()):
    if f.GetReference().startswith('G') or f.GetReference() == 'LOGO1':
        logo = f; continue
    b.Delete(f)

REFPOS = {}   # per-ref silk reference offsets (dx, dy) from part centre, tuned against DRC
# ---- unconnected-pin net names, as the schematic netlist gives them
import re as _re
NCNETS = {}
_net = open(os.path.join(ST, 'net.net'), encoding='utf8').read()
for chunk in _re.split(r'\(net\s*\(code', _net)[1:]:
    m = _re.search(r'\(name "(unconnected-[^"]+)"\)', chunk)
    if not m: continue
    for r_, p_ in _re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', chunk):
        NCNETS[(r_, p_)] = m.group(1)
print('nc nets', len(NCNETS))
# ---- nets
netnames = sorted({n for p in P for n in p['pins'].values() if n})
nets = {}
for n in netnames:
    ni = pcbnew.NETINFO_ITEM(b, '/' + n)
    b.Add(ni); nets[n] = ni

def load(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(ST, 'AEGIS.pretty') if lib == 'AEGIS' else STD + lib + '.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None: raise SystemExit('cannot load ' + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

def add_field(fp, name, value):
    fp.SetField(name, value)
    f = fp.GetField(name); f.SetVisible(False); f.SetLayer(pcbnew.F_Fab)

for p in P:
    val, fpid, lcsc, mpn, mfr = CAT[p['key']]
    fp = load(fpid)
    fp.SetReference(p['ref']); fp.SetValue(val)
    if lcsc: add_field(fp, 'LCSC', lcsc)
    if mpn: add_field(fp, 'MPN', mpn)
    if mfr: add_field(fp, 'Manufacturer', mfr)
    if p['note']: add_field(fp, 'Note', p['note'])
    fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText('') if hasattr(pcbnew, 'FIELD_T_DESCRIPTION') else None
    x, y, rot = p['pcb']
    b.Add(fp)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    fp.SetPath(pcbnew.KIID_PATH('/' + sym_uuids[p['ref']]))
    fp.SetSheetname('/'); fp.SetSheetfile('MotorcycleBLC.kicad_sch')
    if p['key'] in NOBOM:
        fp.SetExcludedFromBOM(True)
    if p['key'] in NOBOM or p['dnp']:
        fp.SetExcludedFromPosFiles(True)
    if p['dnp']: fp.SetDNP(True)
    for pad in fp.Pads():
        n = p['pins'].get(pad.GetNumber())
        if n: pad.SetNet(nets[n])
        elif (p['ref'], pad.GetNumber()) in NCNETS:
            nn = NCNETS[(p['ref'], pad.GetNumber())]
            if nn not in nets:
                nets[nn] = pcbnew.NETINFO_ITEM(b, nn); b.Add(nets[nn])
            pad.SetNet(nets[nn])
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); r.SetTextThickness(mm(0.15))
    r.SetLayer(pcbnew.F_Fab)          # rev 4 is dense: refdes on the fab layer; route_power.py adds functional silk labels
    for it in list(fp.GraphicalItems()):
        if it.GetClass() == 'PCB_TEXT' and it.GetLayer() == pcbnew.F_SilkS:
            it.SetLayer(pcbnew.F_Fab)
    if p['key'] == 'TP':
        fp.SetValue(p['pins']['1'])      # labelled by route_power.py
    elif r.GetLayer() == pcbnew.F_SilkS:
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        r.SetTextAngleDegrees(0)
        dx, dy = REFPOS.get(p['ref'], (0, None))
        r.SetPosition(pcbnew.VECTOR2I(mm(x + dx), bb.GetTop() - mm(0.75) if dy is None else mm(y + dy)))

# logo footprint (LOGO1): centred on design.LOGO and scaled to its width (idempotent: scales from the current size)
if logo is not None:
    logo.SetPosition(pcbnew.VECTOR2I(0, 0)); logo.SetOrientationDegrees(0)
    shapes = [it for it in logo.GraphicalItems() if it.GetClass() == 'PCB_SHAPE']
    bb = shapes[0].GetBoundingBox()
    for s in shapes[1:]: bb.Merge(s.GetBoundingBox())
    sc = mm(LOGO['w']) / bb.GetWidth(); c = bb.GetCenter()
    for s in shapes:
        s.Move(pcbnew.VECTOR2I(-c.x, -c.y)); s.Scale(sc)
    for f in logo.GetFields(): f.SetPosition(pcbnew.VECTOR2I(0, 0))
    logo.SetPosition(pcbnew.VECTOR2I(mm(LOGO['x']), mm(LOGO['y'])))
    pcbnew.FootprintSave(os.path.join(ST, 'AEGIS.pretty'), logo)   # keep the library copy identical to the scaled board copy
b.Save(PCB)
print('placed', len(P))
