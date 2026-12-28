"""Place all footprints on the board (run with KiCad's python). Usage: pcbplace.py <stage dir>"""
import sys, os, json
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from design import P, CAT

ST = sys.argv[1]
PCB = os.path.join(ST, 'MotorcycleBLC.kicad_pcb')
STD = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0') + '/share/kicad/footprints/'
sym_uuids = json.load(open(os.path.join(HERE, 'sym_uuids.json')))
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(PCB)
# ---- clear old content (keep Edge.Cuts outline + logo)
for t in list(b.GetTracks()): b.Delete(t)
for z in list(b.Zones()): b.Delete(z)
for d in list(b.GetDrawings()):
    if d.GetLayerName() != 'Edge.Cuts': b.Delete(d)
logo = None
for f in list(b.GetFootprints()):
    if f.GetReference().startswith('G') or f.GetReference() == 'LOGO1':
        logo = f; continue
    b.Delete(f)

REFPOS = {'U8': (-3.6, 3.4), 'U2': (-9.4, 0), 'D1': (0, 2.0), 'J5': (2.6, 0), 'J6': (2.6, 0)}   # per-ref silk reference offsets (dx, dy) from part centre, tuned against DRC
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
    if p['key'] in ('TP', 'HOLE'):
        fp.SetExcludedFromBOM(True)
    if p['key'] in ('TP', 'HOLE') or p['dnp']:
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
    if p['ref'][0] in 'RCH' or p['ref'].startswith('TP'):
        r.SetLayer(pcbnew.F_Fab)      # dense passives: refdes on fab layer only
    for it in list(fp.GraphicalItems()):
        if it.GetClass() == 'PCB_TEXT' and it.GetLayer() == pcbnew.F_SilkS:
            it.SetLayer(pcbnew.F_Fab)
    if p['key'] == 'TP':
        fp.SetValue(p['pins']['1']); v = fp.Value(); v.SetLayer(pcbnew.F_SilkS); v.SetVisible(True)
        v.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); v.SetTextThickness(mm(0.15))
        v.SetTextAngleDegrees(0); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y + (2.0 if int(p['ref'][2:]) % 2 else -2.0))))
    elif r.GetLayer() == pcbnew.F_SilkS:
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        r.SetTextAngleDegrees(0)
        dx, dy = REFPOS.get(p['ref'], (0, None))
        r.SetPosition(pcbnew.VECTOR2I(mm(x + dx), bb.GetTop() - mm(0.75) if dy is None else mm(y + dy)))

# logo footprint (LOGO1) is kept where it is
b.Save(PCB)
print('placed', len(P))
