"""Hand-route the rev 5 power and lamp-current paths (locked) and add the silkscreen labels.
Usage: route_power.py <pcb>.  Coordinates follow the part positions in design.py."""
import pcbnew, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import REV_TEXT, GND_FANOUT, BOARD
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
# VIN_F: F1.2 -> D5 anode (2); the TVS D3.2 and C3.1 hang off it
f2 = pad('F1', '2'); d5a = pad('D5', '2'); nf = f2[2]
path([XY(f2), XY(d5a)], 1.5, nf)
d3 = pad('D3', '2'); path([XY(d3), (d3[0], f2[1])], 1.2, nf)
c3 = pad('C3', '1'); path([XY(c3), (c3[0], d5a[1])], 0.6, nf)
# +12V: D5 cathode -> bus along the top edge (C18) -> L78M05 input; trunk down to the VN7140 VCC pins (8 top, 5 bottom, right side)
d5k = pad('D5', '1'); n12 = d5k[2]; BY = d5k[1]
u8 = pad('U1', '8'); u5 = pad('U1', '5'); u7 = pad('U1', '7'); u6 = pad('U1', '6')
TX = 80.0
vin = pad('U4', '1')
path([XY(d5k), (TX, BY), (vin[0] - 1.0, BY), XY(vin)], 1.2, n12)
c18 = pad('C18', '1'); seg(XY(c18), (c18[0], BY), 1.0, n12)
path([(TX, BY), (TX, u5[1])], 1.0, n12)
seg(XY(u8), (TX, u8[1]), 0.8, n12); seg(XY(u5), (TX, u5[1]), 0.8, n12)
c19 = pad('C19', '1'); seg(XY(c19), (TX, c19[1]), 0.5, n12)
c24 = pad('C24', '1'); seg(XY(c24), (c24[0], BY), 1.0, n12)     # straight up into the SS54 cathode pad
r24 = pad('R24', '1'); seg(XY(r24), (TX, r24[1]), 0.4, n12)
# BRAKE: U1 OUT (6,7, between the VCC pins) -> 2 vias -> B.Cu -> J1.3 ; TVS D4.1 on F.Cu to J1.3
nb = u6[2]; j3 = pad('J1', '3'); d4 = pad('D4', '1')
seg(XY(u7), XY(u6), 0.6, nb)
oy = (u6[1] + u7[1]) / 2; VX = u6[0] + 1.85
seg((u6[0], oy), (VX, oy), 0.9, nb)
via(VX, oy - 0.45, nb); via(VX, oy + 0.45, nb)
path([(VX, oy), (j3[0] + 3.0, oy), (j3[0] + 1.9, j3[1]), XY(j3)], 1.2, nb, pcbnew.B_Cu)
path([XY(d4), (d4[0] - 1.3, j3[1]), XY(j3)], 1.2, nb)
# GND fanout vias (locked) so the autorouter routes around them
last = None
for ref, n, vxy, bends in GND_FANOUT:
    p = pad(ref, n)
    if vxy is not None:
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(vxy[0]), mm(vxy[1]))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
        v.SetNet(p[2]); v.SetLocked(True); b.Add(v); last = vxy
    path([XY(p)] + bends + [last], 0.25, p[2])
b.Save(sys.argv[1]); print('power routed')

# ---- front silkscreen labels (no back silkscreen)
def text(s, x, y, size=1.0, angle=0, just=None):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.12, 0.15 * size)))
    t.SetTextAngleDegrees(angle)
    if just is not None: t.SetHorizJustify(just)
    b.Add(t)
L, R = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT
for n, lab in (('1', '12V'), ('2', 'GND'), ('3', 'BRAKE')):
    x, y, _ = pad('J1', n); text(lab, BOARD['x0'] + 0.7, y + 2.3, 1.0, 0, L)      # harness pads
text(REV_TEXT[0], REV_TEXT[1], REV_TEXT[2], 1.0)
f = fp['SW1']; text('BOOT', pcbnew.ToMM(f.GetPosition().x) + 1.4, pcbnew.ToMM(f.GetPosition().y) - 3.6, 1.0)
# no LED labels: with the lid on, the LEDs are only seen through the light pipes
b.Save(sys.argv[1]); print('labels added')
