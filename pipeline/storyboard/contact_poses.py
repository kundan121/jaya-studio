"""JAY-77 helper: contact sheet of the approved sheet views (selected.json) for picking storyboard cut-outs. Read-only on sources."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]
F = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 14)
tiles = []
for lead in ('hollis', 'mosh'):
    d = rf'D:\youtube_channel\characters\{lead}\sheets'
    sel = json.load(open(os.path.join(d, 'selected.json'), encoding='utf-8'))
    for k, v in sel.items():
        if k.startswith('_') or not (k.startswith('pose') or k.startswith('turn')):
            continue
        im = Image.open(os.path.join(d, v)).convert('RGB'); im.thumbnail((160, 240))
        t = Image.new('RGB', (170, 262), 'white'); t.paste(im, (5, 2))
        ImageDraw.Draw(t).text((4, 244), f'{lead[0]}:{k}', fill='black', font=F); tiles.append(t)
cols = 9; rows = (len(tiles) + cols - 1) // cols
S = Image.new('RGB', (cols * 170, rows * 262), 'white')
for i, t in enumerate(tiles):
    S.paste(t, ((i % cols) * 170, (i // cols) * 262))
S.save(out, quality=85); print(len(tiles), S.size)
