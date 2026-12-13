"""JAY-83: upscale comparison sheet. Extracts one frame from the source and each x4 output (ffmpeg), shows the full frame of the
source and a same-region crop (in source coordinates, scaled x4) for: source lanczos x4, each upscaler.
usage: python.exe -I upscale_sheet_r2.py <out.jpg> --frame 40 --box x,y,w,h (source px) [--name model=path ...]"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
FF = r'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--src', required=True); ap.add_argument('--frame', type=int, default=40)
ap.add_argument('--box', required=True); ap.add_argument('--name', action='append', default=[]); ap.add_argument('--cell', type=int, default=520)
a = ap.parse_args()
x, y, w, h = map(int, a.box.split(','))
tmp = tempfile.mkdtemp()
def frame(path, tag):
    p = os.path.join(tmp, tag + '.png')
    subprocess.run([FF, '-v', 'error', '-y', '-i', path, '-vf', rf'select=eq(n\,{a.frame})', '-vframes', '1', p], check=True)
    return Image.open(p).convert('RGB')
src = frame(a.src, 'src'); SW, SH = src.size
tiles = [('source (lanczos x4)', src.crop((x, y, x + w, y + h)).resize((w * 4, h * 4), Image.LANCZOS))]
for spec in a.name:
    n, p = spec.split('=', 1); im = frame(p, n); k = im.size[0] / SW
    tiles.append((f'{n} ({im.size[0]}x{im.size[1]})', im.crop((int(x * k), int(y * k), int((x + w) * k), int((y + h) * k))).resize((w * 4, h * 4), Image.LANCZOS)))
C = a.cell; ch = int(C * h / w); lab = 22
full = src.copy(); ImageDraw.Draw(full).rectangle((x, y, x + w, y + h), outline='red', width=2); full.thumbnail((C, ch * 2))
cols = 3; rows = (len(tiles) + 1 + cols - 1) // cols
sheet = Image.new('RGB', (C * cols, (ch + lab) * rows), 'white'); d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 15)
except Exception: f = ImageFont.load_default()
items = [(f'source frame {a.frame} ({SW}x{SH}), crop box in red', full)] + tiles
for i, (t, im) in enumerate(items):
    cx, cy = (i % cols) * C, (i // cols) * (ch + lab)
    im = im.copy(); im.thumbnail((C - 4, ch)); sheet.paste(im, (cx + 2, cy + lab)); d.text((cx + 4, cy + 3), t, fill='black', font=f)
sheet.save(a.out, quality=90); print(a.out, sheet.size)
