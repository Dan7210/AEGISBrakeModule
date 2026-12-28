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
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1]); print('stitching vias', n)
