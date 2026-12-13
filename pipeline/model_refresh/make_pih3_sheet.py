r"""JAY-9: side-by-side sheet for one shot (EVALUATION ONLY, never published): keyframe, then LTX-2.5 distilled (round 2),
pi-H3 1.5 4-step and H3 Flash first-frame (FL2VA) per seed, every 16th frame.
usage: python.exe -I make_pih3_sheet.py <out.jpg> [--test v3_two_chars] [--seeds 620201]"""
import argparse, glob, os
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--test', default='v3_two_chars')
ap.add_argument('--seeds', default='620201'); ap.add_argument('--w', type=int, default=240)
a = ap.parse_args()
R2 = r'D:\studio_media\output\jay83_vframes'; H3 = r'C:\work\studio_media_r2\eval_h3\vframes'
KF = {'v3_two_chars': r'D:\studio_media\comfyui\input\jay62\kf_both_start.png', 'v1_i2v_hollis': r'D:\studio_media\comfyui\input\jay62\kf_hollis_start.png'}
rows = [('start keyframe', '', [KF[a.test]])]
for s in a.seeds.split(','):
    rows.append(('LTX-2.5 distilled', f'seed {s}', sorted(glob.glob(os.path.join(R2, a.test, f'ltx25_distilled_s{s}_*_.png')))))
    rows.append(('pi-H3 1.5 (4 step)', f'seed {s}', sorted(glob.glob(os.path.join(H3, a.test, f'EVAL_PIH3_4step_s{s}_*_.png')))))
    rows.append(('H3 Flash first-frame', f'seed {s}', sorted(glob.glob(os.path.join(H3, a.test, f'EVAL_H3_hyperflow_flash_fl2va_int8_s{s}_*_.png')))))
W = a.w; H = int(W * 9 / 16); left = 190; cols = 8
sheet = Image.new('RGB', (left + W * cols, 24 + len(rows) * (H + 6)), 'white'); d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 14)
except Exception: f = ImageFont.load_default()
d.text((6, 4), f'{a.test}  (EVALUATION ONLY - MiniMax H3 licence; not for publication or training)  every 16th frame', fill='black', font=f)
for i, (t1, t2, ims) in enumerate(rows):
    y = 24 + i * (H + 6); d.text((6, y + 4), t1, fill='black', font=f); d.text((6, y + 24), t2, fill='dimgray', font=f)
    for j, p in enumerate(ims[:cols]):
        im = Image.open(p).convert('RGB'); im.thumbnail((W, H)); sheet.paste(im, (left + j * W + (W - im.width) // 2, y + (H - im.height) // 2))
sheet.save(a.out, quality=85); print(a.out, sheet.size)
