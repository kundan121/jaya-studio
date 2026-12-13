r"""JAY-107: side-by-side sheet for one shot (EVALUATION ONLY, never published): row 1 = keyframe + approved masters used as
references; then the round-2 clips (LTX-2.5 distilled, Wan Q8) and the H3 Flash clips, every 16th frame side by side.
usage: python.exe -I make_h3_sheet.py <out.jpg> [--test v3_two_chars]"""
import argparse, glob, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--test', default='v3_two_chars'); ap.add_argument('--w', type=int, default=240)
a = ap.parse_args()
R2 = r'D:\studio_media\output\jay83_vframes'; H3 = r'C:\work\studio_media_r2\eval_h3\vframes'
KF = {'v3_two_chars': r'D:\studio_media\comfyui\input\jay62\kf_both_start.png', 'v1_i2v_hollis': r'D:\studio_media\comfyui\input\jay62\kf_hollis_start.png'}
refs = [KF[a.test]] + sorted(glob.glob(r'D:\studio_media\comfyui\input\eval_h3\hollis_turn_*.png'))
if a.test == 'v3_two_chars': refs += sorted(glob.glob(r'D:\studio_media\comfyui\input\eval_h3\mosh_turn_*.png'))
rows = [('references', 'keyframe + approved masters', refs)]
for m in ('ltx25_distilled_s620201', 'wan22_q8_720p_s620201'):
    rows.append(('round 2: ' + m.rsplit('_s', 1)[0], 'seed ' + m.rsplit('_s', 1)[1], sorted(glob.glob(os.path.join(R2, a.test, m + '_*_.png')))))
for s in (620201, 620202, 620203):
    rows.append(('EVAL_H3 Flash int8', f'seed {s}', sorted(glob.glob(os.path.join(H3, a.test, f'EVAL_H3_hyperflow_flash_int8_s{s}_*_.png')))))
W = a.w; H = int(W * 9 / 16); left = 210; cols = 9
sheet = Image.new('RGB', (left + W * cols, 24 + len(rows) * (H + 6)), 'white'); d = ImageDraw.Draw(sheet)
try: f = ImageFont.truetype('arial.ttf', 14)
except Exception: f = ImageFont.load_default()
d.text((6, 4), f'{a.test}  (EVALUATION ONLY - MiniMax H3 licence; not for publication or training)  frames every 16th', fill='black', font=f)
for i, (t1, t2, ims) in enumerate(rows):
    y = 24 + i * (H + 6); d.text((6, y + 4), t1, fill='black', font=f); d.text((6, y + 24), t2, fill='dimgray', font=f)
    for j, p in enumerate(ims[:cols]):
        im = Image.open(p).convert('RGB'); im.thumbnail((W, H)); sheet.paste(im, (left + j * W + (W - im.width) // 2, y + (H - im.height) // 2))
sheet.save(a.out, quality=85); print(a.out, sheet.size)
