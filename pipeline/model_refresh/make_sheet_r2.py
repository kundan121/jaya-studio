"""JAY-83: side-by-side sample sheet across the round-2 output folders (r2_8190/8191/8192, jay83/<test>/<model>_s<seed>_*.png).
One row per test, one column per model, one seed. Optional reference column (approved sheet per row, in --refs order).
usage: python.exe -I make_sheet_r2.py <out.jpg> --tests t1_hollis,t2_mosh --models a,b [--seed 620101] [--refs p1,p2] [--cell 420]"""
import argparse, glob, os, re
from PIL import Image, ImageDraw, ImageFont, ImageStat
ROOTS = [rf'D:\studio_media\output\r2_{p}\jay83' for p in (8191, 8192, 8193)] + [r'D:\studio_media\output\mr8190\jay83']
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tests', required=True); ap.add_argument('--models', required=True)
ap.add_argument('--seed', default='620101'); ap.add_argument('--cell', type=int, default=420); ap.add_argument('--refs', default='')
ap.add_argument('--labels', default='', help='display names for the model columns, comma-separated')
a = ap.parse_args()
tests, models = a.tests.split(','), a.models.split(',')
labels = a.labels.split(',') if a.labels else models
pick = {}
for root in ROOTS:
    for t in tests:
        for p in sorted(glob.glob(os.path.join(root, t, '*.png'))):
            m = re.match(r'(.+)_s(\d+)_\d+_\.png$', os.path.basename(p))
            if not m or m.group(1) not in models or m.group(2) != a.seed: continue
            if ImageStat.Stat(Image.open(p).convert('L').resize((64, 36))).mean[0] < 2: continue  # black (NaN) output
            pick[(t, m.group(1))] = p
refs = [r for r in a.refs.split(',') if r]
cols = (['approved sheet'] if refs else []) + labels
C = a.cell; ch = int(C * 928 / 1664); lab = 24; left = 130
sheet = Image.new('RGB', (left + C * len(cols), lab + (ch + lab) * len(tests)), 'white')
d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 15)
except Exception: f = ImageFont.load_default()
for j, m in enumerate(cols): d.text((left + j * C + 6, 4), m, fill='black', font=f)
for i, t in enumerate(tests):
    y = lab + i * (ch + lab); d.text((6, y + ch // 2), t, fill='black', font=f)
    if refs:
        r = Image.open(refs[i % len(refs)]).convert('RGB'); r.thumbnail((C - 4, ch)); sheet.paste(r, (left + 2, y))
    for j, m in enumerate(models):
        p = pick.get((t, m)); x = left + (j + (1 if refs else 0)) * C
        if not p: d.text((x + 6, y + ch // 2), '(not run)', fill='gray', font=f); continue
        im = Image.open(p).convert('RGB'); im.thumbnail((C - 4, ch)); sheet.paste(im, (x + 2, y))
sheet.save(a.out, quality=88); print(a.out, sheet.size, len(pick), 'images')
