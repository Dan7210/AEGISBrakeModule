import pcbnew, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import BOARD, ANTENNA_KEEPOUT, P
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.FromMM
gnd=b.FindNet('/GND')
for z in list(b.Zones()):
    if not z.GetIsRuleArea(): b.Delete(z)
for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    o=z.Outline(); o.NewOutline()
    for x,y in [(BOARD['x0'],BOARD['y0']),(BOARD['x1'],BOARD['y0']),(BOARD['x1'],BOARD['y1']),(BOARD['x0'],BOARD['y1'])]: o.Append(mm(x),mm(y))
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName('GND_'+('F' if layer==pcbnew.F_Cu else 'B')); b.Add(z)
# rev 5.1: the L78M05 tab is its heat path, so it joins the pours solidly instead of through thermal spokes
for f in b.GetFootprints():
    if f.GetReference() == 'U4':
        for p in f.Pads():
            if p.GetNetname() == '/GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1]); print('poured')

# ---- GND stitching vias wherever both pours have solid copper around the point
import math
VR = 0.3; R = 0.9   # via radius; required solid-copper radius
zf = [z for z in b.Zones() if z.GetZoneName() == 'GND_F'][0]
zb = [z for z in b.Zones() if z.GetZoneName() == 'GND_B'][0]
def solid(z, layer, x, y):
    return all(z.HitTestFilledArea(layer, pcbnew.VECTOR2I(mm(x + R * math.cos(a)), mm(y + R * math.sin(a))))
               for a in [k * math.pi / 4 for k in range(8)]) and z.HitTestFilledArea(layer, pcbnew.VECTOR2I(mm(x), mm(y)))
holes = [p['pcb'][:2] for p in P if p['key'] == 'HOLE']     # mounting holes: keep the screw-head area clear
placed = []
T = pcbnew.ToMM
holes_all = [(T(v.GetPosition().x), T(v.GetPosition().y), T(v.GetDrill()) / 2) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA']
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x > 0:
            holes_all.append((T(p.GetPosition().x), T(p.GetPosition().y), T(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
n = 0
ax0, ay0, ax1, ay1 = ANTENNA_KEEPOUT or (0, 0, 0, 0)
y = BOARD['y0'] + 1.5
while y < BOARD['y1'] - 1.0:
    x = BOARD['x0'] + 1.5
    while x < BOARD['x1'] - 1.0:
        ok = not (ANTENNA_KEEPOUT and ax0 - 0.5 < x < ax1 and ay0 - 0.5 < y < ay1 + 0.5)    # antenna keep-out
        ok = ok and all(math.hypot(x - hx, y - hy) > 3.4 for hx, hy in holes)
        ok = ok and all(math.hypot(x - px, y - py) > 3.0 for px, py in placed)
        ok = ok and all(math.hypot(x - hx, y - hy) - hr - 0.15 > 0.4 for hx, hy, hr in holes_all)
        if ok and solid(zf, pcbnew.F_Cu, x, y) and solid(zb, pcbnew.B_Cu, x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
            v.SetNet(gnd); b.Add(v); placed.append((x, y)); n += 1
        x += 0.5
    y += 0.5

# ---- rev 5.1: thermal vias around the L78M05 tab, and a via fence along the BRAKE run on B.Cu
def solid_r(z, layer, x, y, r):
    return z.HitTestFilledArea(layer, pcbnew.VECTOR2I(mm(x), mm(y))) and all(
        z.HitTestFilledArea(layer, pcbnew.VECTOR2I(mm(x + r * math.cos(a)), mm(y + r * math.sin(a))))
        for a in [k * math.pi / 8 for k in range(16)])
def try_via(x, y, r, spacing, tag):
    if any(math.hypot(x - px, y - py) < spacing for px, py in placed): return False
    if any(math.hypot(x - hx, y - hy) - hr - 0.15 < 0.45 for hx, hy, hr in holes_all): return False
    if not (BOARD['x0'] + 0.8 < x < BOARD['x1'] - 0.8 and BOARD['y0'] + 0.8 < y < BOARD['y1'] - 0.8): return False
    if not (solid_r(zf, pcbnew.F_Cu, x, y, r) and solid_r(zb, pcbnew.B_Cu, x, y, r)): return False
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetNet(gnd); b.Add(v); placed.append((x, y)); holes_all.append((x, y, 0.15)); extra[tag] += 1
    return True
extra = {'tab': 0, 'fence': 0}
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
tab = [p for f in b.GetFootprints() if f.GetReference() == 'U4' for p in f.Pads() if p.GetNetname() == '/GND'][0]
bb = tab.GetBoundingBox(); tx0, ty0, tx1, ty1 = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
for d in (0.75, 1.5, 2.25):                      # rings just outside the tab, closest first
    yy = ty0 - d
    while yy <= ty1 + d + 1e-6:
        xx = tx0 - d
        while xx <= tx1 + d + 1e-6:
            if not (tx0 - d + 0.01 < xx < tx1 + d - 0.01 and ty0 - d + 0.01 < yy < ty1 + d - 0.01):
                try_via(xx, yy, 0.4, 1.1, 'tab')
            xx += 0.25
        yy += 0.25
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/BRAKE' and t.GetLayer() == pcbnew.B_Cu]:
    x1, y1, x2, y2 = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
    L = math.hypot(x2 - x1, y2 - y1)
    if L < 0.5: continue
    ux, uy = (x2 - x1) / L, (y2 - y1) / L; nx, ny = -uy, ux
    off = T(t.GetWidth()) / 2 + 0.75
    s = 0.0
    while s <= L:
        for sgn in (1, -1):
            for extra_off in (0.0, 0.25, 0.5):
                if try_via(x1 + ux * s + sgn * nx * (off + extra_off), y1 + uy * s + sgn * ny * (off + extra_off), 0.36, 1.4, 'fence'): break
        s += 0.25
print('thermal vias at U4 tab', extra['tab'], 'BRAKE fence vias', extra['fence'])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1]); print('stitching vias', n)
