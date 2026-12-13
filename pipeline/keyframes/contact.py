r"""JAY-79: contact sheet of images with labels (plates, prop sheets, keyframes).
usage: python.exe -I contact.py --out <sheet.jpg> [--cols 4] [--width 360] <img>[=label] ...
"""
import argparse, os
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--cols', type=int, default=4); ap.add_argument('--width', type=int, default=360)
ap.add_argument('imgs', nargs='+')
a = ap.parse_args()
items = []
for s in a.imgs:
    p, _, lab = s.partition('=')
    im = Image.open(p).convert('RGB')
    im = im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS)
    items.append((im, lab or os.path.basename(p)[:-4]))
cell_h = max(im.height for im, _ in items) + 30
rows = (len(items) + a.cols - 1) // a.cols
sheet = Image.new('RGB', (a.cols * (a.width + 10) + 10, rows * cell_h + 10), 'white')
d = ImageDraw.Draw(sheet)
for i, (im, lab) in enumerate(items):
    x = 10 + (i % a.cols) * (a.width + 10); y = 10 + (i // a.cols) * cell_h
    sheet.paste(im, (x, y)); d.text((x + 2, y + im.height + 4), lab, fill='black')
sheet.save(a.out, quality=90)
print(a.out)
