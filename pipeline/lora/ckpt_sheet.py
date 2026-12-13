r"""JAY-9: contact sheet of the LoRA checkpoint test (ckpt_test.py): one row per checkpoint, one column per test shot,
first row = the two control views (model sheet). usage: python.exe -I ckpt_sheet.py --lead hollis <out.jpg>"""
import argparse, glob, os
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--lead', required=True); ap.add_argument('--w', type=int, default=220)
ap.add_argument('--ckpts', default='none,ws2-000002,ws2-000004,ws2-000006,ws2-000008,ws2-000010,ws2-000012,final')
a = ap.parse_args()
root = rf'D:\studio_media\output\jay9_ckpt\{a.lead}'
off = 2  # ws2 was warm-started from epoch 2
def label(c):
    c, _, var = c.partition('+')
    v = f' +{var} prompt' if var else ''
    if c == 'none': return 'no LoRA (baseline)' + v, ''
    if c == 'final': return 'final' + v, 'epoch 16'
    base, _, s = c.partition('@')
    return c + v, f'epoch {int(base.split("-")[1]) + off}' + (f' at {float(s):.0%} strength' if s else '')
rows = [('model sheet', 'controls', [rf'D:\studio_media\lora\{a.lead}\dataset_qa\turn_front__plain.png', rf'D:\studio_media\lora\{a.lead}\dataset_qa\turn_34__plain.png'])]
for c in a.ckpts.split(','):
    ims = [sorted(glob.glob(os.path.join(root, c, f'shot{i}_s*_.png')))[-1:] for i in range(6)]
    rows.append((*label(c), [x[0] if x else None for x in ims]))
W = a.w; left = 170; cols = 6
sheet = Image.new('RGB', (left + W * cols, 26 + len(rows) * (W + 6)), 'white'); d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 14)
except Exception: f = ImageFont.load_default()
d.text((6, 5), f'{a.lead} Edit-2511 LoRA checkpoints, 6 new test shots, same seeds (690101-690106)', fill='black', font=f)
for i, (t1, t2, ims) in enumerate(rows):
    y = 26 + i * (W + 6); d.text((6, y + 4), t1, fill='black', font=f); d.text((6, y + 24), t2, fill='dimgray', font=f)
    for j, p in enumerate(ims[:cols]):
        if not p: continue
        im = Image.open(p).convert('RGB'); im.thumbnail((W, W)); sheet.paste(im, (left + j * W + (W - im.width) // 2, y + (W - im.height) // 2))
sheet.save(a.out, quality=85); print(a.out, sheet.size)
