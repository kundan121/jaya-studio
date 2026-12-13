r"""JAY-62: video sample sheet. One row per clip (test x model x seed), the extracted frames (every 16th) side by side.
usage: python.exe -I make_video_sheet.py <out.jpg> [--rows test/model_s<seed>,...]"""
import argparse, glob, os
from PIL import Image, ImageDraw, ImageFont
ROOT = r'D:\studio_media\output\jay62_vframes'
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--rows', required=True); ap.add_argument('--w', type=int, default=300)
a = ap.parse_args()
rows = a.rows.split(','); W = a.w; H = int(W * 480 / 832); left = 330; lab = 22
cols = 6
sheet = Image.new('RGB', (left + W * cols, lab + len(rows) * (H + 6)), 'white'); d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 15)
except Exception: f = ImageFont.load_default()
for j in range(cols): d.text((left + j * W + 4, 3), f'frame {j * 16}', fill='black', font=f)
for i, r in enumerate(rows):
    test, clip = r.split('/'); y = lab + i * (H + 6)
    d.text((6, y + 4), test, fill='black', font=f); d.text((6, y + 24), clip, fill='dimgray', font=f)
    for j, p in enumerate(sorted(glob.glob(os.path.join(ROOT, test, f'{clip}_*_.png')))[:cols]):
        im = Image.open(p).convert('RGB').resize((W, H)); sheet.paste(im, (left + j * W, y))
sheet.save(a.out, quality=88); print(a.out, sheet.size)
