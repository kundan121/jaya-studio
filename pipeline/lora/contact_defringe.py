r"""JAY-168: zoomed contact sheet of composite edges, v1 (dataset\) next to v2 (dataset_v2\), for the Art Director's
rim review before the retrain. Per composite: 5 edge crops (top = ears/hood top, upper-left and upper-right silhouette
= hood/shoulders, lower-left and lower-right = arms/tail/feet), 48x48 source px at 3x (nearest neighbour), each as a
v1|v2 pair. Crop centres are matte-edge points at least 30 px from the image border.
Also logs the edge-peak rim diagnostic (continuity_qa\edge_halo.rim_peak, L* lighter than 4 px in and out) per file.
Run: D:\studio_media\envs\comfy\python.exe -I contact_defringe.py <lead> [--rows 16]
Out : D:\studio_media\lora\<lead>\contact_defringe_pNN.jpg, rim_v1_v2.json
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'continuity_qa'))
from edge_halo import rim_peak  # noqa: E402
import qa_lib as q  # noqa: E402

R, Z, MARGIN = 24, 3, 30
T = 2 * R * Z


def rim(im, m):
    L = q.srgb_to_lab(np.asarray(im, dtype=np.float64) / 255.0)[..., 0]
    ok = np.zeros_like(m)
    ok[MARGIN:-MARGIN, MARGIN:-MARGIN] = True
    return rim_peak(L, m, ok)


def points(m):
    edge = m & ~ndimage.binary_erosion(m)
    H, W = m.shape
    edge[:MARGIN], edge[-MARGIN:], edge[:, :MARGIN], edge[:, -MARGIN:] = False, False, False, False
    ys, xs = np.nonzero(edge)
    if not len(ys):
        return []
    y0, y1 = ys.min(), ys.max()
    mid = y0 + 0.45 * (y1 - y0)
    out = [(ys.min(), int(np.median(xs[ys == ys.min()])))]
    for sel in (ys < mid, ys >= mid):
        if sel.any():
            a, b = ys[sel], xs[sel]
            out.append((int(np.median(a[b == b.min()])), int(b.min())))
            out.append((int(np.median(a[b == b.max()])), int(b.max())))
    return out


def tile(im, p):
    y, x = p
    return im.crop((x - R, y - R, x + R, y + R)).resize((T, T), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lead')
    ap.add_argument('--rows', type=int, default=16)
    ap.add_argument('--suffix', default='v2')
    a = ap.parse_args()
    base = rf'D:\studio_media\lora\{a.lead}'
    man = json.load(open(os.path.join(base, f'composite_manifest_{a.suffix}.json'), encoding='utf-8'))
    items = [i for i in man['items'] if i['kind'] == 'composite']
    stats, rows = [], []
    for it in items:
        m = np.asarray(Image.open(it['matte']).convert('L')) > 127
        v1, v2 = Image.open(it['v1_file']).convert('RGB'), Image.open(it['file']).convert('RGB')
        r1, r2 = rim(v1, m), rim(v2, m)
        name = os.path.basename(it['file'])
        stats.append({'file': name, 'v1': r1, 'v2': r2})
        P = points(m)
        row = Image.new('RGB', (5 * (2 * T + 4) + 4 * 10, T + 18), 'white')
        d = ImageDraw.Draw(row)
        d.text((2, 2), f"{name}   rim peak v1 {r1['mean']:.2f} / {100 * r1['share_over_5']:.1f}%   v2 {r2['mean']:.2f} / {100 * r2['share_over_5']:.1f}%",
               fill='black')
        x = 0
        for p in P:
            row.paste(tile(v1, p), (x, 18))
            row.paste(tile(v2, p), (x + T + 4, 18))
            d.text((x + 2, 20), 'v1', fill='red')
            d.text((x + T + 6, 20), a.suffix, fill='lime')
            x += 2 * T + 4 + 10
        rows.append(row)
        print(name, r1['mean'], r1['share_over_5'], '->', r2['mean'], r2['share_over_5'], flush=True)
    pages = [rows[i:i + a.rows] for i in range(0, len(rows), a.rows)]
    for n, pg in enumerate(pages, 1):
        sh = Image.new('RGB', (pg[0].width, sum(r.height + 6 for r in pg)), (200, 200, 200))
        y = 0
        for r in pg:
            sh.paste(r, (0, y))
            y += r.height + 6
        sh.save(os.path.join(base, f'contact_defringe_{a.suffix}_p{n:02d}.jpg'), quality=90)
    mean = lambda k, f: round(float(np.mean([s[k][f] for s in stats])), 3)
    summ = {'lead': a.lead, 'n': len(stats), 'v1_mean': mean('v1', 'mean'), 'v1_share': mean('v1', 'share_over_5'),
            'v2_mean': mean('v2', 'mean'), 'v2_share': mean('v2', 'share_over_5'), 'pages': len(pages), 'items': stats}
    json.dump(summ, open(os.path.join(base, f'rim_v1_{a.suffix}.json'), 'w', encoding='utf-8'), indent=1)
    print({k: v for k, v in summ.items() if k != 'items'})


if __name__ == '__main__':
    main()
