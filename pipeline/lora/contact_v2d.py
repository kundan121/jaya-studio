r"""JAY-168 (Art Director comment ac37b538): small contact sheet of 8 re-backgrounded plain originals (4 turnarounds +
4 expressions): per view a small full image, then 5 edge crops at 3x (48x48 source px, nearest neighbour) as
plain-grey original | v2d pairs. turn_front / turn_34 are the control images: their v2d cut is the preview copy
(v2d_control_recut_preview), not a training target.
Run: D:\studio_media\envs\comfy\python.exe -I contact_v2d.py   Out: D:\studio_media\lora\mosh\contact_v2d_originals.jpg
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from contact_defringe import points, tile, T, rim  # noqa: E402

BASE = r'D:\studio_media\lora\mosh'
VIEWS = ['turn_front', 'turn_34', 'turn_side', 'turn_back', 'expr_03_surprised', 'expr_05_smug', 'expr_10_confused', 'expr_14_crying']


def main():
    man = json.load(open(os.path.join(BASE, 'composite_manifest_v2d.json'), encoding='utf-8'))
    by = {}
    for it in man['items']:
        if it['kind'] in ('original', 'original_flat'):
            by[it['view']] = it
    rows = []
    TH = T  # thumbnail height
    for v in VIEWS:
        it = by[v]
        new = it.get('recut_preview') or it['file']
        plain = it['v2c_file'] if it['kind'] == 'original_flat' else it['file']
        mpath = it.get('matte') or os.path.join(BASE, 'mattes', f'{v}.png')
        m = np.asarray(Image.open(mpath).convert('L')) > 127
        A, B = Image.open(plain).convert('RGB'), Image.open(new).convert('RGB')
        r1, r2 = rim(A, m), rim(B, m)
        th = B.copy()
        th.thumbnail((TH, TH))
        P = points(m)
        row = Image.new('RGB', (TH + 10 + 5 * (2 * T + 4) + 4 * 10, T + 18), 'white')
        d = ImageDraw.Draw(row)
        role = ' (control: preview only)' if it['kind'] == 'original' else ''
        d.text((2, 2), f"{v}  tone {it.get('tone')}{role}   rim peak plain {r1['mean']:.2f} -> v2d {r2['mean']:.2f}", fill='black')
        row.paste(th, (0, 18))
        x = TH + 10
        for p in P:
            row.paste(tile(A, p), (x, 18))
            row.paste(tile(B, p), (x + T + 4, 18))
            d.text((x + 2, 20), 'plain', fill='red')
            d.text((x + T + 6, 20), 'v2d', fill='lime')
            x += 2 * T + 4 + 10
        rows.append(row)
        print(v, r1['mean'], '->', r2['mean'], flush=True)
    sh = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 6 for r in rows)), (200, 200, 200))
    y = 0
    for r in rows:
        sh.paste(r, (0, y))
        y += r.height + 6
    out = os.path.join(BASE, 'contact_v2d_originals.jpg')
    sh.save(out, quality=90)
    print(out, sh.size)


if __name__ == '__main__':
    main()
