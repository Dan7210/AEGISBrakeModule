"""Hand-route the rev 4 power and lamp-current paths (locked), add the antenna keep-out and the silkscreen labels.
Usage: route_power.py <pcb>.  Coordinates follow the part positions in design.py."""
import pcbnew, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import ANTENNA_KEEPOUT, REV_TEXT
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM
fp = {f.GetReference(): f for f in b.GetFootprints()}
def pad(ref, n):
    p = [q for q in fp[ref].Pads() if q.GetNumber() == n][0]
    return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNet()
def seg(a, c, w, net, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
    t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net); t.SetLocked(True); b.Add(t)
def path(pts, w, net, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]): seg(a, c, w, net, layer)
def via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4))
    v.SetNet(net); v.SetLocked(True); b.Add(v)
XY = lambda q: q[:2]

# VIN_RAW: J1.1 -> F1.1
j1 = pad('J1', '1'); f1 = pad('F1', '1')
path([XY(j1), (f1[0], j1[1]), XY(f1)], 1.5, j1[2])
# VIN_F: F1.2 -> D5 anode (2); TVS D3.2 and C3.1 hang off it
f2 = pad('F1', '2'); d5a = pad('D5', '2'); nf = f2[2]
path([XY(f2), XY(d5a)], 1.5, nf)
d3 = pad('D3', '2'); path([XY(d3), (d3[0], f2[1])], 1.2, nf)
c3 = pad('C3', '1'); path([XY(c3), (c3[0], c3[1] - 0.8), (f2[0] - 0.3, f2[1] + 0.6)], 0.6, nf)
# +12V bus: D5 cathode -> C18, C19, R24 along the top edge
d5k = pad('D5', '1'); n12 = d5k[2]; BY = d5k[1]
r24 = pad('R24', '1'); path([XY(d5k), (r24[0], BY)], 1.2, n12)
# +12V trunk down to the VN7140 VCC loop (pins 8 top, 5 bottom, right side); lamp current only flows here
u8 = pad('U1', '8'); u5 = pad('U1', '5'); u7 = pad('U1', '7'); u6 = pad('U1', '6')
TX0 = 77.0; TX = 77.8
path([(TX0, BY), (TX0, u8[1] - 1.0), (TX, u8[1]), (TX, u5[1])], 1.2, n12)
seg(XY(u8), (TX, u8[1]), 0.8, n12); seg(XY(u5), (TX, u5[1]), 0.8, n12)
# buck input: bus -> C12.1 -> U4 VIN + EN -> C17.1
c12 = pad('C12', '1'); vin = pad('U4', '5'); en = pad('U4', '4'); c17 = pad('C17', '1')
BX = 83.6
path([(BX, BY), (BX, c12[1]), XY(c12)], 0.8, n12)
path([XY(c12), (vin[0], c12[1] + 1.2), XY(vin)], 0.6, n12)
seg(XY(vin), XY(en), 0.4, n12); path([XY(en), (en[0] + 0.6, c17[1]), XY(c17)], 0.4, n12)
# buck switch node + bootstrap: U4 SW -> C2.2 -> L1.1, U4 CB -> C2.1
sw = pad('U4', '6'); c2s = pad('C2', '2'); l1 = pad('L1', '1'); cb = pad('U4', '1'); c2b = pad('C2', '1')
path([XY(sw), (c2s[0] + 0.5, sw[1]), XY(c2s), XY(l1)], 0.6, sw[2])
path([XY(cb), (c2b[0] + 0.5, cb[1]), XY(c2b)], 0.4, cb[2])
# BRAKE: U1 OUT (6,7, inside the VCC loop) -> 2 vias -> B.Cu -> J1.3 ; TVS D4.1 on F.Cu to J1.3
nb = u6[2]; j3 = pad('J1', '3'); d4 = pad('D4', '1')
seg(XY(u7), XY(u6), 0.6, nb)
oy = (u6[1] + u7[1]) / 2; VX = 76.3
seg((u6[0], oy), (VX, oy), 0.9, nb)
via(VX, oy - 0.45, nb); via(VX, oy + 0.45, nb)
path([(VX, oy), (66.0, oy), (j3[0], oy - 3.6), XY(j3)], 1.2, nb, pcbnew.B_Cu)
path([XY(d4), (j3[0], d4[1] - 1.2), XY(j3)], 1.2, nb)

# antenna keep-out (both copper layers): no tracks, vias or pour beside and under the module antenna
z = pcbnew.ZONE(b); z.SetIsRuleArea(True)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
o = z.Outline(); o.NewOutline()
ax0, ay0, ax1, ay1 = ANTENNA_KEEPOUT
for x, y in [(ax0, ay0), (ax1, ay0), (ax1, ay1), (ax0, ay1)]: o.Append(mm(x), mm(y))
z.SetZoneName('ANTENNA_KEEPOUT'); b.Add(z)
b.Save(sys.argv[1]); print('power routed')

# ---- front silkscreen labels (no back silkscreen)
def text(s, x, y, size=1.0, angle=0, just=None):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.12, 0.15 * size)))
    t.SetTextAngleDegrees(angle)
    if just is not None: t.SetHorizJustify(just)
    b.Add(t)
for n, lab, dx, dy, j in (('1', '+12V', 0, 2.4, None), ('2', 'GND', 0, 2.4, None), ('3', 'BRAKE', 1.7, 0, pcbnew.GR_TEXT_H_ALIGN_LEFT)):
    x, y, _ = pad('J1', n); text(lab, x + dx, y + dy, 1.0, 0, j)      # harness pads
for ref, lab, dx, dy in (('TP1', 'RX', 0, -2.0), ('TP2', 'TX', 0, -2.0), ('TP3', 'GND', -0.4, 2.0), ('TP4', '3V3', 0.4, 2.0)):
    x, y, _ = pad(ref, '1'); text(lab, x + dx, y + dy)
for ref, lab in (('D2', 'PWR'), ('D1', 'LAMP')):
    x, y, _ = pad(ref, '1'); text(lab, x - 1.0, y, 1.0, 0, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
for ref, lab, dx in (('SW1', 'BOOT', -4.35), ('SW2', 'RESET', 4.45)):     # vertical, in the gaps beside the switches
    f = fp[ref]; text(lab, pcbnew.ToMM(f.GetPosition().x) + dx, pcbnew.ToMM(f.GetPosition().y), 1.0, 90)
text(REV_TEXT[0], REV_TEXT[1], REV_TEXT[2])
b.Save(sys.argv[1]); print('labels added')
