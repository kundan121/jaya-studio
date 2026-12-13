r"""JAY-9: quick BiRefNet matte test on a few hard views before the full composite run.
usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I test_matte.py
Writes D:\studio_media\lora\_test\<lead>_<view>.png (composite on the hallway) and prints matte coverage."""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import composite as C  # noqa: E402

OUT = r'D:\studio_media\lora\_test'
VIEWS = {'mosh': ['turn_side', 'turn_back', 'pose_10_lying', 'hands'], 'hollis': ['turn_34', 'pose_05_pointing', 'hands']}
os.makedirs(OUT, exist_ok=True)
model = C.load_birefnet()
bg = Image.open(sorted(__import__('glob').glob(os.path.join(C.BG_DIR, 'hallway_s*.png')))[-1]).convert('RGB')
for lead, views in VIEWS.items():
    man = json.load(open(os.path.join(C.CH, lead, 'training_manifest.json'), encoding='utf-8'))
    for it in man['images']:
        if not any(it['view'] == v or it['view'].startswith(v) for v in views):
            continue
        img = Image.open(os.path.join(C.CH, lead, it['file'])).convert('RGB')
        al = C.matte(model, img)
        cov, lost, bgc = C.coverage(img, al)
        b = C.cover_crop(bg, img.size)
        comp = Image.composite(img, b, al)
        comp.save(os.path.join(OUT, f'{lead}_{it["view"]}.png'))
        # must-fail: erase the top 6 % of the matte's box (the ears) and check the coverage test catches it
        import numpy as np
        m = np.asarray(al).copy()
        ys = np.nonzero(m > 127)[0]
        cut = ys.min() + int(0.06 * (ys.max() - ys.min()))
        m[:cut] = 0
        cov2, lost2, _ = C.coverage(img, Image.fromarray(m))
        print(lead, it['view'], 'coverage', cov, 'lost px', lost, '| ears cut:', cov2, lost2,
              'CAUGHT' if cov2 > C.SOLID_MAX else 'MISSED', '| whole:', 'OK' if cov <= C.SOLID_MAX else 'REJECTED', flush=True)
