"""JAY-62: side-by-side sample sheet. One row per test, one column per model, first available seed.
Skips takes listed in EXCLUDE (e.g. the sage-attention black Z-Image takes) and all-black images.
usage: python.exe -I make_sheet.py <out.jpg> [--tests t1,t2] [--models a,b] [--seed 620101] [--frames dir]"""
import argparse, glob, os, re
from PIL import Image, ImageDraw, ImageFont, ImageStat
ROOT = r'D:\studio_media\output\mr8190\jay62'
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tests', default=''); ap.add_argument('--models', default='')
ap.add_argument('--seed', default=''); ap.add_argument('--cell', type=int, default=480); ap.add_argument('--refs', default='')
a = ap.parse_args()
tests = [t for t in sorted(os.listdir(ROOT)) if os.path.isdir(os.path.join(ROOT, t))]
if a.tests: tests = [t for t in tests if t.split('_')[0] in a.tests.split(',') or t in a.tests.split(',')]
pick = {}
for t in tests:
    for p in sorted(glob.glob(os.path.join(ROOT, t, '*.png'))):
        m = re.match(r'(.+)_s(\d+)_\d+_\.png$', os.path.basename(p))
        if not m: continue
        mid, seed = m.groups()
        if a.models and mid not in a.models.split(','): continue
        if a.seed and seed != a.seed: continue
        im = Image.open(p).convert('L').resize((64, 36))
        if ImageStat.Stat(im).mean[0] < 2: continue  # black (NaN) output
        pick.setdefault((t, mid), p)
models = sorted({m for _, m in pick}, key=lambda m: (a.models.split(',').index(m) if a.models and m in a.models.split(',') else 99, m))
refs = [r for r in a.refs.split(',') if r]
cols = (['reference'] if refs else []) + models
C = a.cell; ch = int(C * 928 / 1664); lab = 26; left = 170
sheet = Image.new('RGB', (left + C * len(cols), lab + (ch + lab) * len(tests)), 'white')
d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 16)
except Exception: f = ImageFont.load_default()
for j, m in enumerate(cols): d.text((left + j * C + 6, 4), m, fill='black', font=f)
for i, t in enumerate(tests):
    y = lab + i * (ch + lab); d.text((6, y + ch // 2), t, fill='black', font=f)
    if refs:
        r = Image.open(refs[i % len(refs)]).convert('RGB'); r.thumbnail((C, ch)); sheet.paste(r, (left, y))
    for j, m in enumerate(models):
        p = pick.get((t, m))
        x = left + (j + (1 if refs else 0)) * C
        if not p: d.text((x + 6, y + ch // 2), '(not run)', fill='gray', font=f); continue
        im = Image.open(p).convert('RGB'); im.thumbnail((C - 4, ch)); sheet.paste(im, (x + 2, y))
        d.text((x + 6, y + ch + 3), os.path.basename(p)[:60], fill='dimgray', font=f)
sheet.save(a.out, quality=88); print(a.out, sheet.size, len(pick), 'images')
