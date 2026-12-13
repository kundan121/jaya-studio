r"""JAY-9: contact sheet of one lead's composites (for the by-eye check of feet, tails and edges).
usage: python.exe -I contact_sheet.py <lead> [kind]   -> D:\studio_media\lora\<lead>\contact_<kind>.jpg"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

lead = sys.argv[1]
kind = sys.argv[2] if len(sys.argv) > 2 else 'composite'
man = json.load(open(rf'D:\studio_media\lora\{lead}\composite_manifest.json', encoding='utf-8'))
items = [i for i in man['items'] if i['kind'] == kind]
T = 230
cols = 10
rows = math.ceil(len(items) / cols)
sheet = Image.new('RGB', (cols * T, rows * (T + 14)), 'white')
d = ImageDraw.Draw(sheet)
for n, it in enumerate(items):
    im = Image.open(it['file']).convert('RGB')
    im.thumbnail((T, T))
    x, y = (n % cols) * T, (n // cols) * (T + 14)
    sheet.paste(im, (x + (T - im.width) // 2, y + 14))
    d.text((x + 2, y + 1), f"{it['view'][:16]} {it.get('background', '')[:10]}", fill='black')
out = rf'D:\studio_media\lora\{lead}\contact_{kind}.jpg'
sheet.save(out, quality=85)
print(out, len(items))
