"""Estimate JLCPCB Economic PCBA cost from live JLC part data. Usage: cost.py <bom.csv> <jlc json dir> <smd joints/board> <tht joints/board>"""
import csv, json, sys, os, math
bom, jd, smdj, thtj = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
# calibrated against JLC's rev 4 quote (rev4_cost_5boards.pdf): setup $8.24, stencil $1.55, 8 Extended parts $24.72,
# confirm parts placement $0.45, nitrogen reflow $0.91
FEE = dict(setup=8.24, stencil=1.55, ext=3.09, joint=0.0016, tht_joint=0.0173, pcb5=2.00, nitrogen=0.91, confirm=0.45)
# X-ray inspection: charged per leadless part fitted that JLC X-rays (LGA/BGA in practice: rev 3's QFN accelerometer and
# the ESP32 module were not charged, rev 4's LGA-12 was). Tiers per piece, jlcpcb.com/help/article/pcb-assembly-price
XRAY_PKGS = ('LGA', 'BGA')
XRAY_TIERS = ((10, 1.64), (50, 0.82), (200, 0.49), (500, 0.33), (1000, 0.25), (3000, 0.16), (10**9, 0.082))
lines = []
for r in csv.DictReader(open(bom)):
    c = r['LCSC Part #']; q = len(r['Designator'].split(','))
    d = json.load(open(os.path.join(jd, c + '.json'), encoding='utf8'))['data']
    lines.append(dict(c=c, name=r['Comment'], q=q, lib=d.get('componentLibraryType'), pref=d.get('preferredComponentFlag'),
                      stock=d.get('stockCount'), loss=d.get('lossNumber') or 0, minp=d.get('minPurchaseNum') or 1,
                      prices=sorted(d.get('prices') or [], key=lambda p: p['startNumber']), proc=d.get('assemblyProcess'),
                      xray=any(k in (r['Footprint'] or '').upper() for k in XRAY_PKGS)))
def unit(l, n):
    p = [x for x in l['prices'] if x['startNumber'] <= n] or l['prices'][:1]
    return p[-1]['productPrice']
def order(N):
    parts = 0; ext = 0; rows = []
    for l in lines:
        n = max(l['q'] * N + l['loss'], l['minp']); cost = n * unit(l, n); parts += cost
        isext = l['lib'] == 'expand' and not l['pref']
        ext += isext
        rows.append((l, n, cost, isext))
    xq = sum(l['q'] for l in lines if l['xray']) * N
    xray = xq * next(p for top, p in XRAY_TIERS if xq <= top) if xq else 0.0
    fees = (FEE['setup'] + FEE['stencil'] + FEE['nitrogen'] + FEE['confirm'] + xray + ext * FEE['ext']
            + smdj * N * FEE['joint'] + thtj * N * FEE['tht_joint'])
    pcb = FEE['pcb5'] if N <= 5 else FEE['pcb5'] * math.ceil(N / 5) * 0 + (2.0 if N <= 5 else 2.0 + 0.6 * (N - 5))
    return parts, fees, ext, pcb, rows
for N in (2, 5, 10, 30):
    parts, fees, ext, pcb, rows = order(N)
    if N == 2:
        print('%-10s %-20s %3s %-6s %-5s %7s %5s %4s %8s' % ('LCSC', 'part', 'q', 'lib', 'pref', 'stock', 'buy', 'loss', 'cost@2'))
        for l, n, cost, isext in rows:
            print('%-10s %-20s %3d %-6s %-5s %7s %5d %4d %8.3f' % (l['c'], l['name'][:20], l['q'], l['lib'], l['pref'], l['stock'], n, l['loss'], cost))
    tot = parts + fees + pcb
    print('N=%-3d parts $%7.2f  fees $%6.2f (ext parts %d)  pcb $%5.2f  TOTAL $%7.2f  per board $%6.2f' % (N, parts, fees, ext, pcb, tot, tot / N))
