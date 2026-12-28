"""dev: quick top-view PNG of pads, courtyards, tracks and refs. Usage: draw.py <pcb> <png> [scale px/mm]"""
import pcbnew, sys
from PIL import Image, ImageDraw, ImageFont
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; K = float(sys.argv[3]) if len(sys.argv) > 3 else 24
bb = b.GetBoardEdgesBoundingBox(); X0, Y0 = T(bb.GetLeft()) - 1, T(bb.GetTop()) - 1
W, H = int((T(bb.GetWidth()) + 2) * K), int((T(bb.GetHeight()) + 2) * K)
im = Image.new('RGB', (W, H), (20, 30, 20)); d = ImageDraw.Draw(im)
P = lambda x, y: ((x - X0) * K, (y - Y0) * K)
try: font = ImageFont.truetype('arial.ttf', int(K * 0.55))
except Exception: font = ImageFont.load_default()
for z in b.Zones():
    for i in range(z.Outline().OutlineCount()):
        o = z.Outline().Outline(i); pts = [P(T(o.CPoint(j).x), T(o.CPoint(j).y)) for j in range(o.PointCount())]
        d.polygon(pts, outline=(200, 60, 200) if z.GetIsRuleArea() else (60, 60, 120))
for t in b.GetTracks():
    col = (200, 60, 60) if t.GetLayer() == pcbnew.F_Cu else (60, 90, 220)
    if t.GetClass() == 'PCB_VIA':
        x, y = T(t.GetPosition().x), T(t.GetPosition().y); r = T(t.GetWidth(pcbnew.F_Cu)) / 2
        d.ellipse([P(x - r, y - r), P(x + r, y + r)], fill=(220, 200, 60))
    else:
        d.line([P(T(t.GetStart().x), T(t.GetStart().y)), P(T(t.GetEnd().x), T(t.GetEnd().y))], fill=col, width=max(1, int(T(t.GetWidth()) * K)))
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    for i in range(cy.OutlineCount()):
        o = cy.Outline(i); pts = [P(T(o.CPoint(j).x), T(o.CPoint(j).y)) for j in range(o.PointCount())]
        if len(pts) > 2: d.polygon(pts, outline=(120, 120, 120))
    for q in f.Pads():
        sh = q.GetEffectivePolygon(pcbnew.F_Cu) if q.IsOnLayer(pcbnew.F_Cu) else None
        if sh is None: continue
        for i in range(sh.OutlineCount()):
            o = sh.Outline(i); pts = [P(T(o.CPoint(j).x), T(o.CPoint(j).y)) for j in range(o.PointCount())]
            if len(pts) > 2: d.polygon(pts, fill=(190, 150, 70) if q.GetNetname() != 'GND' else (110, 150, 110))
    x, y = T(f.GetPosition().x), T(f.GetPosition().y)
    d.text(P(x, y), f.GetReference(), fill=(255, 255, 255), font=font, anchor='mm')
for s in b.GetDrawings():
    if s.GetLayer() == pcbnew.Edge_Cuts and s.GetClass() == 'PCB_SHAPE':
        d.line([P(T(s.GetStart().x), T(s.GetStart().y)), P(T(s.GetEnd().x), T(s.GetEnd().y))], fill=(230, 230, 0), width=2)
im.save(sys.argv[2]); print(W, H)
