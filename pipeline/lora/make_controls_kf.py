r"""JAY-168 (Art Director comment fcc126fa, 12 Dec 2026): keyframe-time control test, no training.
Mosh's control images (turn_front, turn_34) re-cut with the v2c method (decontaminated colour, 1 px erosion, graded alpha
cap, no blur; same code as composite_v2d.py) and placed on two flat tones:
  A = cool grey #6E7881, B = warm hallway-like tone #C9B98F.
The Bible originals (dataset_qa\turn_*__plain.png) are only read. New folder lora\mosh\controls_kf\ with a manifest
(sha256 per file plus the source sha256). Copies for ComfyUI go to comfyui\input\jay9ckpt\mosh_ctrl<A|B>\.
Refuses to overwrite. Run: D:\studio_media\envs\musubi\Scripts\python.exe -I make_controls_kf.py
"""
import hashlib, json, os, shutil, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from composite_v2c import defringe_soft  # noqa: E402
from contact_defringe import rim  # noqa: E402

BASE = r'D:\studio_media\lora\mosh'
OUTD = os.path.join(BASE, 'controls_kf')
INP = r'D:\studio_media\comfyui\input\jay9ckpt'
VARIANTS = {'A': '#6E7881', 'B': '#C9B98F'}


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    if os.path.exists(OUTD):
        sys.exit(f'{OUTD} exists: not overwriting')
    v2c = json.load(open(os.path.join(BASE, 'composite_manifest_v2c.json'), encoding='utf-8'))
    grey = {it['view']: it['grey_bg_rgb'] for it in v2c['items'] if it['kind'] == 'composite'}
    erode = v2c['defringe']['erode_px']
    os.makedirs(OUTD)
    rec = {'task': 'JAY-168', 'comment': 'fcc126fa', 'method': 'v2c defringe (composite_v2c.defringe_soft) on flat tone',
           'erode_px': erode, 'variants': VARIANTS, 'items': []}
    for view in ('turn_front', 'turn_34'):
        src = os.path.join(BASE, 'dataset_qa', f'{view}__plain.png')
        img = Image.open(src).convert('RGB')
        al = Image.open(os.path.join(BASE, 'mattes', f'{view}.png')).convert('L')
        F, a1 = defringe_soft(img, al, grey[view], erode)
        m = np.asarray(al) > 127
        for k, hx in VARIANTS.items():
            rgb = tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))
            B = np.empty_like(F); B[...] = rgb
            comp = Image.fromarray(np.clip(np.round(F * a1[..., None] + B * (1 - a1[..., None])), 0, 255).astype(np.uint8))
            dst = os.path.join(OUTD, f'{view}__ctrl{k}.png')
            comp.save(dst)
            cdir = os.path.join(INP, f'mosh_ctrl{k}'); os.makedirs(cdir, exist_ok=True)
            cdst = os.path.join(cdir, f'{view}.png')
            if os.path.exists(cdst):
                sys.exit(f'{cdst} exists: not overwriting')
            shutil.copyfile(dst, cdst)
            r = rim(comp, m)
            rec['items'].append({'view': view, 'variant': k, 'bg': hx, 'file': dst, 'sha256': sha(dst), 'comfy_input': cdst,
                                 'source': src, 'source_sha256': sha(src), 'rim_mean': round(r['mean'], 3),
                                 'rim_share_over_5': round(r['share_over_5'], 3), 'rim_source_plain': round(rim(img, m)['mean'], 3)})
            print(view, k, hx, 'rim', round(r['mean'], 2), flush=True)
    json.dump(rec, open(os.path.join(OUTD, 'manifest.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main()
