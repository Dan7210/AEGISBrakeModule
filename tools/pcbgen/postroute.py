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

# vias the autorouter left too close to the board edge: nudge them inward, dragging their track ends along
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from design import BOARD
EDGE = 0.36
n_e = 0
for v in [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']:
    x, y, r = T(v.GetPosition().x), T(v.GetPosition().y), T(v.GetWidth(pcbnew.F_Cu)) / 2
    nx = min(max(x, BOARD['x0'] + EDGE + r), BOARD['x1'] - EDGE - r)
    ny = min(max(y, BOARD['y0'] + EDGE + r), BOARD['y1'] - EDGE - r)
    if (nx, ny) == (x, y) or v.IsLocked(): continue
    old = v.GetPosition(); new = pcbnew.VECTOR2I(mm(nx), mm(ny))
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK': continue
        if t.GetStart() == old: t.SetStart(new)
        if t.GetEnd() == old: t.SetEnd(new)
    v.SetPosition(new); n_e += 1
    print('edge via %s moved %.2f,%.2f -> %.2f,%.2f' % (v.GetNetname(), x, y, nx, ny))

# tracks the autorouter ran along a straight board edge (it keeps only its 0.2 mm clearance there, DRC wants 0.3):
# move the track ends that sit in the edge zone inward, dragging joined tracks and vias along. Ends on pads stay.
TEDGE = 0.31
def on_pad(pt):
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.HitTest(pt): return True
    return False
n_t = 0
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and not t.IsLocked()]:
    w = T(t.GetWidth()) / 2
    lim = dict(x0=BOARD['x0'] + TEDGE + w, x1=BOARD['x1'] - TEDGE - w, y0=BOARD['y0'] + TEDGE + w, y1=BOARD['y1'] - TEDGE - w)
    for pt in (t.GetStart(), t.GetEnd()):
        x, y = T(pt.x), T(pt.y)
        nx = min(max(x, lim['x0']), lim['x1']); ny = min(max(y, lim['y0']), lim['y1'])
        if (nx, ny) == (x, y) or on_pad(pt): continue
        old = pcbnew.VECTOR2I(pt.x, pt.y); new = pcbnew.VECTOR2I(mm(nx), mm(ny))
        for u in b.GetTracks():
            if u.GetClass() == 'PCB_VIA':
                if u.GetPosition() == old and not u.IsLocked(): u.SetPosition(new)
            else:
                if u.GetStart() == old: u.SetStart(new)
                if u.GetEnd() == old: u.SetEnd(new)
        n_t += 1
        print('edge track end %s moved %.2f,%.2f -> %.2f,%.2f' % (t.GetNetname(), x, y, nx, ny))

# small GND pads that get <2 thermal spokes: connect solid
n_p = 0
for f in b.GetFootprints():
    if f.GetReference() in ('J2', 'U8', 'U2', 'C5'):
        for p in f.Pads():
            if p.GetNetname() == '/GND':
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL); n_p += 1
b.Save(sys.argv[1])
print('widened', n_w, 'vias dropped', n_v, 'edge vias moved', n_e, 'edge track ends moved', n_t, 'solid GND pads', n_p)
