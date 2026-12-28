# towebp.py <render dir> <docs dir> <name>...: crop each render to its content, feather the transparent edges (the shadow
# catcher's faint shadow covers the whole frame), resize, save docs/img/<name>.webp and set its size in docs/index.html.
import sys, os, re
import numpy as np
from PIL import Image
src, docs, names = sys.argv[1], sys.argv[2], sys.argv[3:]
maxw = {'rev5_hero': 1800, 'rev5_top': 1600, 'case_open': 1400, 'case_closed': 1600}
dims = {}
for n in names:
    im = Image.open(os.path.join(src, n + '.png')).convert('RGBA')
    ys, xs = np.nonzero(np.asarray(im)[:, :, 3] > 200)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad = int(0.06 * max(x1 - x0, y1 - y0))
    im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    arr = np.asarray(im).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    fade = np.clip(np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (pad * 0.9), 0, 1)
    arr[:, :, 3] *= fade * fade * (3 - 2 * fade)
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')
    mw = maxw.get(n, 1200)
    if im.width > mw: im = im.resize((mw, round(im.height * mw / im.width)), Image.LANCZOS)
    im.save(os.path.join(docs, 'img', n + '.webp'), 'WEBP', quality=86, method=6)
    dims[n] = im.size
    print(n, im.size)
p = os.path.join(docs, 'index.html'); t = open(p, encoding='utf8').read()
for n, (w, h) in dims.items():
    t = re.sub(r'(src="img/%s\.webp"[^>]*?)width="\d+" height="\d+"' % n, r'\g<1>width="%d" height="%d"' % (w, h), t)
open(p, 'w', encoding='utf8', newline='').write(t)
