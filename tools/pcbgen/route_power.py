"""Hand-route the lamp-current path (locked), add antenna keep-out. Usage: route_power.py <pcb>"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM
fp = {f.GetReference(): f for f in b.GetFootprints()}
def pad(ref, n):
    p = [q for q in fp[ref].Pads() if q.GetNumber() == n][0]
    return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNet()
def seg(a, c, w, net, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
    t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net); t.SetLocked(True); b.Add(t)
def path(pts, w, net):
    for a, c in zip(pts, pts[1:]): seg(a, c, w, net)

# VIN_RAW: J5.1 -> F1.1
x1, y1, n = pad('J5', '1'); fx, fy, _ = pad('F1', '1')
path([(x1, y1), (fx - 0.75, y1), (fx, fy)], 1.5, n)
# VIN_F: F1.2 -> D3.1 -> Q1 D1 (pins 8,7); R16.1
fx2, fy2, nf = pad('F1', '2'); dx, dy, _ = pad('D3', '1'); q8 = pad('Q1', '8'); q7 = pad('Q1', '7')
path([(fx2, fy2), (dx, dy), (dx, q8[1]), (q8[0], q8[1])], 1.5, nf)
seg(q8[:2], q7[:2], 0.6, nf)
r1 = pad('R16', '1'); path([r1[:2], (r1[0], q8[1])], 0.8, nf)
# +12V: Q1 D2 (6,5) -> trunk -> U1 VCC (8 top, 5 bottom, looped on the right) ; R16.2 ; C18 ; buck input C12/C17
q6 = pad('Q1', '6'); q5 = pad('Q1', '5'); n12 = q6[2]
seg(q6[:2], q5[:2], 0.6, n12)
mx = (q6[0] + q5[0]) / 2; TY = 66.8; TX = 83.2
seg((mx, q6[1]), (mx, TY), 1.2, n12)
u8 = pad('U1', '8'); u5 = pad('U1', '5')
path([(mx, TY), (TX, TY), (TX, u5[1])], 1.5, n12)
seg(u8[:2], (TX, u8[1]), 0.6, n12); seg(u5[:2], (TX, u5[1]), 0.6, n12)
r2 = pad('R16', '2'); seg(r2[:2], (r2[0], TY), 0.8, n12)
c18 = pad('C18', '1'); seg(c18[:2], (c18[0], TY), 1.0, n12)
c12 = pad('C12', '1'); c17 = pad('C17', '1')
path([(TX, TY), (c12[0], TY), c12[:2]], 1.0, n12)
path([(c12[0], TY), c17[:2]], 0.8, n12)
# BRAKE: U1 OUT (6,7, between the VCC pins) -> 3 vias -> B.Cu trunk -> J6.1 ; D4.1 on F.Cu to J6.1
u6 = pad('U1', '6'); u7 = pad('U1', '7'); nb = u6[2]; j1 = pad('J6', '1')
oy = (u6[1] + u7[1]) / 2
seg(u7[:2], u6[:2], 0.6, nb); seg((u6[0], oy), (81.4, oy), 0.9, nb)
for vx, vy in ((81.0, oy - 0.4), (81.0, oy + 0.4), (81.8, oy)):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy))); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4))
    v.SetNet(nb); v.SetLocked(True); b.Add(v)
for a_, c_ in zip([(81.0, oy), (j1[0] + 1.8, oy), j1[:2]], [(j1[0] + 1.8, oy), j1[:2]]):
    seg(a_, c_, 1.5, nb, pcbnew.B_Cu)
d4 = pad('D4', '1'); path([d4[:2], (d4[0], oy), (j1[0] + 1.8, oy), j1[:2]], 1.2, nb)

# antenna keep-out (both copper layers) right of the ESP32 pads
z = pcbnew.ZONE(b); z.SetIsRuleArea(True)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
o = z.Outline(); o.NewOutline()
for x, y in [(122.4, 70.0), (130.0, 70.0), (130.0, 101.0), (122.4, 101.0)]: o.Append(mm(x), mm(y))
z.SetZoneName('ANTENNA_KEEPOUT'); b.Add(z)
b.Save(sys.argv[1]); print('power routed')

# ---- silkscreen labels
def text(s, x, y, layer, size=1.0, angle=0, just=None):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.15 * size / 1.0 if size >= 1 else 0.15))
    t.SetTextAngleDegrees(angle)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    if just is not None: t.SetHorizJustify(just)
    b.Add(t)
# one outline for the stacked J5+J6 terminal block (pin-1 dot at J5.1)
def line(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(mm(0.2))
    s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1]))); b.Add(s)
X0, X1, Y0, Y1 = 53.1, 60.7, 74.25, 94.25
for a_, c_ in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0)), ((X0, 84.25), (X1, 84.25))):
    line(a_, c_)
dot = pcbnew.PCB_SHAPE(b); dot.SetShape(pcbnew.SHAPE_T_CIRCLE); dot.SetLayer(pcbnew.F_SilkS); dot.SetWidth(mm(0.3))
dot.SetCenter(pcbnew.VECTOR2I(mm(61.3), mm(76.75))); dot.SetEnd(pcbnew.VECTOR2I(mm(61.45), mm(76.75))); b.Add(dot)
text('AEGIS  rev 3.0', 100.0, 57.2, pcbnew.F_SilkS, 1.2)
for ref, n, lab in (('J5', '1', '+12V IGN'), ('J5', '2', 'GND'), ('J6', '1', 'BRAKE'), ('J6', '2', 'GND')):
    x, y, _ = pad(ref, n)
    text(lab, x + 2.2, y, pcbnew.B_SilkS, 1.0, 0, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
text('USB: config/firmware', 70.0, 109.4, pcbnew.B_SilkS, 1.0)
b.Save(sys.argv[1]); print('labels added')
