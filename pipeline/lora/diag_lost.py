"""JAY-9 diagnostic: what are the pixels a matte drops? (neutral grey = floor shadow / background gradient; coloured = character)."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import composite as C  # noqa: E402
model = C.load_birefnet()
for lead, views in {'mosh': ['turn_side', 'turn_back', 'pose_10_lying'], 'hollis': ['turn_34']}.items():
    man = json.load(open(os.path.join(C.CH, lead, 'training_manifest.json'), encoding='utf-8'))
    for it in man['images']:
        if it['view'] not in views and not any(it['view'].startswith(v) for v in views):
            continue
        img = Image.open(os.path.join(C.CH, lead, it['file'])).convert('RGB')
        al = np.asarray(C.matte(model, img)) > 127
        a = np.asarray(img).astype(int)
        bg = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3)]), 0)
        fg = np.abs(a - bg).max(-1) > C.FG_DIFF
        lost = fg & ~al
        px = a[lost]
        neutral = (px.max(1) - px.min(1)) < 14
        ys, xs = np.nonzero(lost)
        # distance to the matte: dilate the matte step by step
        from scipy import ndimage
        dist = ndimage.distance_transform_edt(~al)
        d = dist[lost]
        print(lead, it['view'], 'lost', int(lost.sum()), 'neutral share', round(float(neutral.mean()), 3),
              'mean rgb', px.mean(0).round(0).tolist(), 'dist px median', float(np.median(d)), 'p90', float(np.percentile(d, 90)),
              'non-neutral within 6px', int(((~neutral) & (d <= 6)).sum()), 'non-neutral beyond 6px', int(((~neutral) & (d > 6)).sum()),
              'rows', int(ys.min()), int(ys.max()), flush=True)
