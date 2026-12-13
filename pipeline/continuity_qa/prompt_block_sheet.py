r"""JAY-9: contact sheet of the prompt-block test (rows: Hollis, Mosh; columns: instr 620101/620102, block 620101/620102).
Writes D:\studio_media\output\mr8190\jay9pb\sheet_prompt_block.jpg"""
import glob
import os
from PIL import Image, ImageDraw

ROOT = r'D:\studio_media\output\mr8190\jay9pb'
COLS = [('instr', 620101), ('instr', 620102), ('block', 620101), ('block', 620102)]
TW, TH = 640, 357
sheet = Image.new('RGB', (TW * 4, (TH + 24) * 2), 'white')
d = ImageDraw.Draw(sheet)
for r, t in enumerate(('t1_hollis', 't2_mosh')):
    for c, (v, s) in enumerate(COLS):
        p = glob.glob(os.path.join(ROOT, t, f'qwen_edit_2511_bf16_{v}_s{s}_*.png'))[0]
        im = Image.open(p).convert('RGB').resize((TW, TH))
        sheet.paste(im, (c * TW, r * (TH + 24) + 24))
        d.text((c * TW + 6, r * (TH + 24) + 6), f'{t} {v} seed {s}', fill='black')
out = os.path.join(ROOT, 'sheet_prompt_block.jpg')
sheet.save(out, quality=88)
print(out)
