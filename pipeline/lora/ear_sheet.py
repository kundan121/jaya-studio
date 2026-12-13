r"""JAY-168: ear-column check at 4x, v1 | v2b | v2c, for the views where v2c changes the most alpha pixels (and so where
v2b could have the stair-stepped cream edge). Crop = 60x60 source px at the top of the matte (the ears), plus the 2nd
ear: the topmost edge point in the other half of the matte box.
Run: D:\studio_media\envs\comfy\python.exe -I ear_sheet.py <lead> <n> <out.jpg>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
lead, n, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
base = rf'D:\studio_media\lora\{lead}'
st = json.load(open(os.path.join(base, 'stats_v1_v2b_v2c.json'), encoding='utf-8'))['items']
man = {os.path.basename(i['file']): i for i in json.load(open(os.path.join(base, 'composite_manifest_v2c.json'), encoding='utf-8'))['items'] if i['kind'] == 'composite'}
seen, pick = set(), []
for s in sorted(st, key=lambda s: -s['alpha_px_changed_vs_v2b']):
    v = man[s['file']]['view']
    if v not in seen:
        seen.add(v); pick.append(s['file'])
    if len(pick) >= n:
        break
R, Z = 30, 4; T = 2 * R * Z
rows = []
for f in pick:
    it = man[f]
    m = np.asarray(Image.open(it['matte']).convert('L')) > 127
    ys, xs = np.nonzero(m)
    cx = (xs.min() + xs.max()) // 2
    pts = []
    for sel in (xs < cx, xs >= cx):
        y = ys[sel].min(); x = int(np.median(xs[sel][ys[sel] == y]))
        pts.append((max(R, y), min(max(R, x), m.shape[1] - R)))
    ims = [Image.open(it['v1_file']), Image.open(it['v2b_file']), Image.open(it['file'])]
    row = Image.new('RGB', (2 * (3 * (T + 4)) + 20, T + 16), 'white'); d = ImageDraw.Draw(row)
    d.text((2, 2), f"{f}   alpha px changed v2b->v2c: {next(s['alpha_px_changed_vs_v2b'] for s in st if s['file'] == f)}", fill='black')
    x0 = 0
    for (y, x) in pts:
        for k, im in enumerate(ims):
            row.paste(im.convert('RGB').crop((x - R, y - R, x + R, y + R)).resize((T, T), Image.NEAREST), (x0 + k * (T + 4), 16))
            d.text((x0 + k * (T + 4) + 2, 18), ['v1', 'v2b', 'v2c'][k], fill='red')
        x0 += 3 * (T + 4) + 20
    rows.append(row)
sh = Image.new('RGB', (rows[0].width, sum(r.height + 6 for r in rows)), (200, 200, 200))
y = 0
for r in rows:
    sh.paste(r, (0, y)); y += r.height + 6
sh.save(outp, quality=92); print(pick)
