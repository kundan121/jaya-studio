r"""JAY-168: zoom the top (ear) crops of one composite: source | v1 | v2b | alpha v1 | alpha v2b | exempt mask, at 6x.
Run: D:\studio_media\envs\comfy\python.exe -I ear_diag.py <lead> <composite basename> <out.png> [--suffix v2b]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import composite_v2 as c2
from contact_defringe import points
lead, name, outp = sys.argv[1:4]
suffix = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == '--suffix' else 'v2b'
man = json.load(open(rf'D:\studio_media\lora\{lead}\composite_manifest_{suffix}.json', encoding='utf-8'))
it = next(i for i in man['items'] if os.path.basename(i['file']) == name)
src = Image.open(it['source']).convert('RGB'); al = Image.open(it['matte']).convert('L')
F, a1 = c2.defringe(src, al, it['grey_bg_rgb'], 1)
a0 = np.asarray(al, dtype=np.float64) / 255
g = np.asarray(it['grey_bg_rgb'], dtype=np.float64); d = F - g; n2 = (d * d).sum(-1)
core = ndimage.distance_transform_edt(a0 > .5) > c2.CORE_PX
ex = (~core) & (n2 < c2.PHYS_MIN_DIFF ** 2) & (a0 > 0.02)
P = points(a0 > .5)
R, Z = 20, 6
T = 2 * R * Z
labels = ['source', 'v1', suffix, 'alpha v1', 'alpha ' + suffix, 'exempt (no cap)']
ims = [src, Image.open(it['v1_file']).convert('RGB'), Image.open(it['file']).convert('RGB'),
       Image.fromarray((a0 * 255).astype(np.uint8)).convert('RGB'), Image.fromarray((np.clip(a1, 0, 1) * 255).astype(np.uint8)).convert('RGB'),
       Image.fromarray((ex * 255).astype(np.uint8)).convert('RGB')]
sh = Image.new('RGB', (6 * (T + 6), 3 * (T + 20)), 'white'); dr = ImageDraw.Draw(sh)
for r, (y, x) in enumerate(P[:3]):
    box = (x - R, y - R, x + R, y + R)
    for c, im in enumerate(ims):
        sh.paste(im.crop(box).resize((T, T), Image.NEAREST), (c * (T + 6), r * (T + 20) + 18))
        dr.text((c * (T + 6) + 2, r * (T + 20) + 2), f'{labels[c]} @({x},{y})', fill='black')
sh.save(outp); print('points', P[:3], 'exempt px', int(ex.sum()))
