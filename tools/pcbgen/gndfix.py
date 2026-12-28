"""Connect GND pads that the pours leave isolated (GND is not autorouted): add a via beside each one, with a short track.
Run after pour.py. Usage: gndfix.py <pcb>"""
import pcbnew, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import BOARD
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; T = pcbnew.ToMM
gnd = b.FindNet('/GND')
VIA_D, VIA_DRILL, TRACK_W, CLR, HOLE_CLR = 0.6, 0.3, 0.3, 0.22, 0.55

def fill():
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.BuildConnectivity()

KC = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0') + '/bin/kicad-cli.exe'
def isolated_pads():
    """GND pads that KiCad's DRC reports as unconnected (the pours are refilled first)."""
    import subprocess, json, tempfile
    b.Save(sys.argv[1])
    rpt = os.path.join(tempfile.mkdtemp(), 'drc.json')
    subprocess.run([KC, 'pcb', 'drc', '--format', 'json', '--refill-zones', '-o', rpt, sys.argv[1]], capture_output=True)
    d = json.load(open(rpt, encoding='utf8'))
    ids = set()
    for u in d.get('unconnected_items', []):
        for it in u.get('items', []):
            if '[/GND]' in it.get('description', '') and it['description'].startswith('Pad'): ids.add(it['uuid'])
    return [p for f in b.GetFootprints() for p in f.Pads() if p.m_Uuid.AsString() in ids]

def obstacles(layer):
    out = []
    for t in b.GetTracks():
        if t.GetNetCode() != gnd.GetNetCode() and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == layer):
            out.append(t.GetEffectiveShape(layer))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(layer) and (p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD):
                out.append(p.GetEffectiveShape(layer))
    return out

holes = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSize().x > 0:
            holes.append((T(p.GetPosition().x), T(p.GetPosition().y), T(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
holes += [(T(v.GetPosition().x), T(v.GetPosition().y), T(v.GetDrill()) / 2) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA']

def all_pads_shapes(exclude):
    return [p.GetEffectiveShape(pcbnew.F_Cu) for f in b.GetFootprints() for p in f.Pads()
            if p.IsOnLayer(pcbnew.F_Cu) and p.m_Uuid.AsString() != exclude]

added = 0
for rnd in range(3):
    fill()
    todo = isolated_pads()
    if not todo: break
    for p in todo:
        px, py = T(p.GetPosition().x), T(p.GetPosition().y)
        reach = max(T(p.GetSize(pcbnew.F_Cu).x), T(p.GetSize(pcbnew.F_Cu).y)) / 2
        obs_f, obs_b = obstacles(pcbnew.F_Cu), obstacles(pcbnew.B_Cu)
        others = all_pads_shapes(p.m_Uuid.AsString())
        done = False
        for d in [reach + 0.35 + 0.1 * k for k in range(24)]:
            for a in range(0, 360, 10):
                x, y = px + d * math.cos(math.radians(a)), py + d * math.sin(math.radians(a))
                if not (BOARD['x0'] + 0.8 < x < BOARD['x1'] - 0.8 and BOARD['y0'] + 0.8 < y < BOARD['y1'] - 0.8): continue
                if any(math.hypot(x - hx, y - hy) - hr - VIA_DRILL / 2 < HOLE_CLR for hx, hy, hr in holes): continue
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(gnd)
                tr = pcbnew.PCB_TRACK(b); tr.SetStart(p.GetPosition()); tr.SetEnd(v.GetPosition()); tr.SetWidth(mm(TRACK_W))
                tr.SetLayer(pcbnew.F_Cu); tr.SetNet(gnd)
                vs_f, vs_b, ts = v.GetEffectiveShape(pcbnew.F_Cu), v.GetEffectiveShape(pcbnew.B_Cu), tr.GetEffectiveShape(pcbnew.F_Cu)
                if any(vs_f.Collide(o, mm(CLR)) for o in obs_f): continue
                if any(vs_b.Collide(o, mm(CLR)) for o in obs_b): continue
                if any(vs_f.Collide(o, mm(0.1)) for o in others): continue           # no via touching any other pad
                if any(ts.Collide(o, mm(CLR)) for o in obs_f): continue
                b.Add(v); b.Add(tr); added += 1
                holes.append((x, y, VIA_DRILL / 2)); done = True
                print('gnd via %s.%s at (%.2f, %.2f)' % (p.GetParentFootprint().GetReference(), p.GetNumber(), x, y))
                break
            if done: break
        if not done:
            # no room for a via: run a straight track to the nearest connected GND pad or via on F.Cu instead
            iso = {q.m_Uuid.AsString() for q in todo}
            targets = [q.GetPosition() for f in b.GetFootprints() for q in f.Pads()
                       if q.GetNetCode() == gnd.GetNetCode() and q.IsOnLayer(pcbnew.F_Cu) and q.m_Uuid.AsString() not in iso]
            targets += [v.GetPosition() for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetCode() == gnd.GetNetCode()]
            targets.sort(key=lambda q: math.hypot(T(q.x) - px, T(q.y) - py))
            for q in targets:
                if math.hypot(T(q.x) - px, T(q.y) - py) > 3.5: break
                tr = pcbnew.PCB_TRACK(b); tr.SetStart(p.GetPosition()); tr.SetEnd(q); tr.SetWidth(mm(TRACK_W)); tr.SetLayer(pcbnew.F_Cu); tr.SetNet(gnd)
                ts = tr.GetEffectiveShape(pcbnew.F_Cu)
                if any(ts.Collide(o, mm(CLR)) for o in obs_f): continue
                b.Add(tr); added += 1; done = True
                print('gnd track %s.%s -> (%.2f, %.2f)' % (p.GetParentFootprint().GetReference(), p.GetNumber(), T(q.x), T(q.y)))
                break
        if not done: print('NO ROOM for a GND via at %s.%s' % (p.GetParentFootprint().GetReference(), p.GetNumber()))
fill()
left = isolated_pads()
b.Save(sys.argv[1])
print('gnd vias/tracks added', added, 'isolated GND pads left', len(left), ' '.join('%s.%s' % (p.GetParentFootprint().GetReference(), p.GetNumber()) for p in left))
