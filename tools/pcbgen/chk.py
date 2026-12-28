"""dev: courtyard overlaps + parts outside the board / inside the antenna keep-out. Usage: chk.py <pcb>"""
import pcbnew, sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import BOARD, ANTENNA_KEEPOUT
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM
boxes = {}; polys = {}
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    if not cy.OutlineCount(): continue
    polys[f.GetReference()] = cy; bb = cy.BBox(); boxes[f.GetReference()] = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
for (a, A), (c, C) in itertools.combinations(boxes.items(), 2):
    ox = min(A[2], C[2]) - max(A[0], C[0]); oy = min(A[3], C[3]) - max(A[1], C[1])
    if ox > 0.01 and oy > 0.01:
        pa = pcbnew.SHAPE_POLY_SET(polys[a]); pa.BooleanIntersection(polys[c])
        if pa.OutlineCount() and pa.Area() > 1e6 * 0.0001: print('overlap %-5s %-5s %.2f x %.2f  area %.3f' % (a, c, ox, oy, pa.Area() / 1e12))
for r, A in boxes.items():
    if A[0] < BOARD['x0'] or A[1] < BOARD['y0'] or A[2] > BOARD['x1'] or A[3] > BOARD['y1']: print('outside', r, ['%.2f' % v for v in A])
if ANTENNA_KEEPOUT:
  ax0, ay0, ax1, ay1 = ANTENNA_KEEPOUT
  for f in b.GetFootprints():
    if f.GetReference() == 'U2': continue
    for q in f.Pads():
        x, y = T(q.GetPosition().x), T(q.GetPosition().y)
        if ax0 - 0.5 < x < ax1 and ay0 < y < ay1: print('pad in antenna keepout', f.GetReference(), q.GetNumber())
