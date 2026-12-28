"""Clean up after Freerouting: widen neck-downs, drop vias that collide with other holes, solid-connect small GND pads.
Usage: postroute.py <pcb>"""
import pcbnew, sys, math
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; T = pcbnew.ToMM
MINW = mm(0.13)
n_w = 0
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetWidth() < MINW:
        t.SetWidth(MINW); n_w += 1

# holes: vias + plated/non-plated pad holes
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
padholes = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x > 0:
            padholes.append((T(p.GetPosition().x), T(p.GetPosition().y), T(min(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
def ends_at(v):
    pos = v.GetPosition(); n = 0
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and (t.GetStart() == pos or t.GetEnd() == pos): n += 1
    return n
GAP = 0.26
dead = set()
for v in vias:
    if v.IsLocked(): continue
    x, y, r = T(v.GetPosition().x), T(v.GetPosition().y), T(v.GetDrill()) / 2
    if any(math.hypot(x - px, y - py) - r - pr < GAP for px, py, pr in padholes):
        dead.add(v.m_Uuid.AsString()); continue
for i, a in enumerate(vias):
    for c in vias[i + 1:]:
        ka, kc = a.m_Uuid.AsString(), c.m_Uuid.AsString()
        if ka in dead or kc in dead: continue
        d = math.hypot(T(a.GetPosition().x - c.GetPosition().x), T(a.GetPosition().y - c.GetPosition().y))
        if d - T(a.GetDrill()) / 2 - T(c.GetDrill()) / 2 < GAP and a.GetNetCode() == c.GetNetCode():
            loser = a if ends_at(a) < ends_at(c) else c
            if not loser.IsLocked(): dead.add(loser.m_Uuid.AsString())
n_v = 0
for v in list(vias):
    if v.m_Uuid.AsString() in dead:
        print('drop via', v.GetNetname(), round(T(v.GetPosition().x), 2), round(T(v.GetPosition().y), 2), 'tracks', ends_at(v))
        b.Delete(v); n_v += 1

# small GND pads that get <2 thermal spokes: connect solid
n_p = 0
for f in b.GetFootprints():
    if f.GetReference() in ('J2', 'U8'):
        for p in f.Pads():
            if p.GetNetname() == '/GND':
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL); n_p += 1
b.Save(sys.argv[1])
print('widened', n_w, 'vias dropped', n_v, 'solid GND pads', n_p)
