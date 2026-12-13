"""JAY-9 diagnostic: paint the pixels that coverage() counts as lost in red, for one view."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import composite as C  # noqa: E402
lead, view = sys.argv[1], sys.argv[2]
man = json.load(open(os.path.join(C.CH, lead, 'training_manifest.json'), encoding='utf-8'))
it = next(i for i in man['images'] if i['view'].startswith(view))
img = Image.open(os.path.join(C.CH, lead, it['file'])).convert('RGB')
al = C.matte(C.load_birefnet(), img)
a = np.asarray(img).astype(float)
bg = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3)]), 0)
lum = a.mean(-1); m = ndimage.uniform_filter(lum, 5)
std = np.sqrt(np.maximum(ndimage.uniform_filter(lum * lum, 5) - m * m, 0))
fg = (np.abs(a - bg).max(-1) > C.FG_DIFF) & (std > C.TEX)
kept = np.asarray(al) > 127
lost = fg & ~kept & ~(ndimage.distance_transform_edt(~kept) <= 2)
o = a.copy(); o[lost] = [255, 0, 0]; o[~kept & ~lost] = o[~kept & ~lost] * 0.6
Image.fromarray(o.astype(np.uint8)).save(rf'D:\studio_media\lora\_test\lost_{lead}_{view}.png')
print('lost', int(lost.sum()))
