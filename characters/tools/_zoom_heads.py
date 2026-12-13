r"""Scratch (JAY-16): head/upper-body zoom strip for checking chosen takes (extra eyes, stripes, shoes, buttons).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 _zoom_heads.py <lead> <out.jpg> view=id[:frac] [view=id[:frac] ...] [--cols 4] [--w 340]
frac = top fraction of the image height to keep (default 0.38; use 1 for whole image, 0.6 for upper body, -0.4 for the bottom 40% = feet).
Reads <lead>/review/candidates.json (written by mk_pick.py sheet). Writes only the out file.
"""
import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\youtube_channel\characters"
ap = argparse.ArgumentParser()
ap.add_argument("lead")
ap.add_argument("out")
ap.add_argument("items", nargs="+")
ap.add_argument("--cols", type=int, default=4)
ap.add_argument("--w", type=int, default=340)
a = ap.parse_args()
cand = json.load(open(rf"{ROOT}\{a.lead}\review\candidates.json", encoding="utf-8"))
try:
    font = ImageFont.truetype("arial.ttf", 18)
except OSError:
    font = ImageFont.load_default()
tiles = []
for it in a.items:
    spec, _, frac = it.partition(":")
    view, _, cid = spec.partition("=")
    frac = float(frac) if frac else 0.38
    f = cand[view][cid]
    if not os.path.isabs(f):
        f = rf"{ROOT}\{a.lead}\sheets\{f}"
    im = Image.open(f).convert("RGB")
    W, H = im.size
    if frac >= 0:
        im = im.crop((0, 0, W, max(1, int(H * frac))))
    else:
        im = im.crop((0, int(H * (1 + frac)), W, H))
    h = int(im.size[1] * a.w / im.size[0])
    im = im.resize((a.w, h), Image.LANCZOS)
    t = Image.new("RGB", (a.w, h + 24), "white")
    t.paste(im, (0, 24))
    ImageDraw.Draw(t).text((4, 2), f"{view}={cid}", fill="black", font=font)
    tiles.append(t)
cols = min(a.cols, len(tiles))
rows = [tiles[i : i + cols] for i in range(0, len(tiles), cols)]
Wt = cols * a.w + (cols - 1) * 6
Ht = sum(max(t.size[1] for t in r) for r in rows) + 6 * (len(rows) - 1)
sheet = Image.new("RGB", (Wt, Ht), "white")
y = 0
for r in rows:
    x = 0
    for t in r:
        sheet.paste(t, (x, y))
        x += a.w + 6
    y += max(t.size[1] for t in r) + 6
sheet.save(a.out, quality=88)
print("wrote", a.out, sheet.size)
