r"""JAY-168 (Art Director comment 8ff0f0d1, 11 Dec 2026): v2c = v2b with a SOFT alpha cap, into a NEW folder dataset_v2c.
v2b switched the alpha cap on/off at |F - sheet grey| = 30. Mosh's cream ear rim sits right at that value, so neighbouring
edge pixels flipped between "exempt, full alpha" and "capped, low alpha": a stair-stepped white ear edge
(pose_01_jumping__convenience_store). v2c ramps the cap weight from 0 at |F - grey| = LO to 1 at HI, so there is no
switch. Pixels with |F - grey| >= HI are treated exactly as in v2b. Everything else (same BiRefNet mattes, decontaminated
colour, 1 px erosion, no blur, backgrounds, contact shadow, captions, originals copied byte for byte) is as v2b.
Also writes per-file stats: rim peak (continuity_qa edge_halo) and edge roughness (alpha total variation in a 3 px band
around the matte edge; top = upper 25 % of the matte box, the ears) for v1, v2b and v2c.
Nothing in dataset\, dataset_v2\ or dataset_v2b\ is changed.
Run: D:\studio_media\envs\comfy\python.exe -I composite_v2c.py --lead mosh
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import composite_v2 as c2  # noqa: E402
from composite import cover_crop, shadow  # noqa: E402
from contact_defringe import rim  # noqa: E402

LO, HI = 30.0, 60.0
OUT = r'D:\studio_media\lora'


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def defringe_soft(img, alpha, grey, erode_px):
    I = np.asarray(img, dtype=np.float64)
    a0 = np.asarray(alpha, dtype=np.float64) / 255.0
    core = ndimage.distance_transform_edt(a0 > 0.5) > c2.CORE_PX
    g = np.asarray(grey, dtype=np.float64)
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    F = I[iy, ix]
    ae = ndimage.grey_erosion(a0, size=(2 * erode_px + 1, 2 * erode_px + 1)) if erode_px > 0 else a0
    d = F - g
    n2 = (d * d).sum(-1)
    a_phys = np.clip(((I - g) * d).sum(-1) / np.maximum(n2, 1.0), 0.0, 1.0)
    w = np.clip((np.sqrt(n2) - LO) / (HI - LO), 0.0, 1.0)
    a1 = np.where(~core, ae * (1 - w) + np.minimum(ae, a_phys) * w, ae)
    return F, a1


def roughness(a, m):
    """alpha total variation in a 3 px band around the matte edge, per edge pixel; whole and top 25 % of the box."""
    edge = m & ~ndimage.binary_erosion(m)
    band = ndimage.binary_dilation(edge, iterations=3)
    tv = np.abs(np.diff(a, axis=0, append=a[-1:])) + np.abs(np.diff(a, axis=1, append=a[:, -1:]))
    ys = np.nonzero(m)[0]
    top = np.zeros_like(m)
    top[: int(ys.min() + 0.25 * (ys.max() - ys.min())) + 1] = True
    f = lambda sel: float(tv[band & sel].sum() / max(1, (edge & sel).sum()))
    return {'all': round(f(np.ones_like(m)), 4), 'top': round(f(top), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', default='mosh')
    a = ap.parse_args()
    base = os.path.join(OUT, a.lead)
    v2b = json.load(open(os.path.join(base, 'composite_manifest_v2b.json'), encoding='utf-8'))
    ds = os.path.join(base, 'dataset_v2c')
    if os.path.exists(ds):
        sys.exit(f'{ds} already exists: not overwriting')
    os.makedirs(ds)
    rec = {k: v2b[k] for k in ('lead', 'trigger', 'source_manifest', 'source_manifest_sha256', 'backgrounds')}
    rec.update({'method': __doc__.strip().splitlines()[0], 'derived_from': os.path.join(base, 'composite_manifest_v2b.json'),
                'derived_from_sha256': sha(os.path.join(base, 'composite_manifest_v2b.json')),
                'defringe': {**v2b['defringe'], 'alpha_cap': f'soft: weight ramps 0->1 for |F-grey| {LO}->{HI}', 'soft_lo': LO, 'soft_hi': HI},
                'items': []})
    stats = []
    for it in v2b['items']:
        if it['kind'] == 'original':
            dst = os.path.join(ds, os.path.basename(it['file']))
            shutil.copyfile(it['file'], dst)
            shutil.copyfile(it['file'][:-4] + '.txt', dst[:-4] + '.txt')
            if sha(dst) != it['sha256']:
                sys.exit(f'{dst}: copy checksum differs')
            rec['items'].append({**it, 'file': dst, 'v2b_file': it['file']})
            continue
        if it['kind'] != 'composite':
            rec['items'].append(it)
            continue
        if sha(it['file']) != it['sha256']:
            sys.exit(f"{it['file']}: v2b checksum differs from its manifest")
        img = Image.open(it['source']).convert('RGB')
        al = Image.open(it['matte']).convert('L')
        bg = cover_crop(Image.open(v2b['backgrounds'][it['background']]['file']).convert('RGB'), img.size)
        bg = Image.composite(Image.new('RGB', img.size, (0, 0, 0)), bg, shadow(img.size, al)) if it['shadow'] else bg.filter(ImageFilter.GaussianBlur(4))
        F, a1 = defringe_soft(img, al, it['grey_bg_rgb'], v2b['defringe']['erode_px'])
        B = np.asarray(bg, dtype=np.float64)
        comp = Image.fromarray(np.clip(np.round(F * a1[..., None] + B * (1 - a1[..., None])), 0, 255).astype(np.uint8))
        dst = os.path.join(ds, os.path.basename(it['file']))
        comp.save(dst)
        shutil.copyfile(it['file'][:-4] + '.txt', dst[:-4] + '.txt')
        rec['items'].append({**it, 'file': dst, 'sha256': sha(dst), 'v2b_file': it['file'], 'v2b_sha256': it['sha256']})
        # stats
        m = np.asarray(al) > 127
        a0 = np.asarray(al, dtype=np.float64) / 255
        _, a2b = c2.defringe(img, al, it['grey_bg_rgb'], v2b['defringe']['erode_px'])
        im1, im2b = Image.open(it['v1_file']).convert('RGB'), Image.open(it['file']).convert('RGB')
        s = {'file': os.path.basename(dst),
             'rough_v1': roughness(a0, m), 'rough_v2b': roughness(a2b, m), 'rough_v2c': roughness(a1, m),
             'rim_v1': rim(im1, m), 'rim_v2b': rim(im2b, m), 'rim_v2c': rim(comp, m),
             'alpha_px_changed_vs_v2b': int((np.abs(a1 - a2b) > 0.1).sum())}
        stats.append(s)
        print(s['file'], 'top rough v1/v2b/v2c', s['rough_v1']['top'], s['rough_v2b']['top'], s['rough_v2c']['top'],
              'rim v2b/v2c', round(s['rim_v2b']['mean'], 2), round(s['rim_v2c']['mean'], 2), 'changed', s['alpha_px_changed_vs_v2b'], flush=True)
    json.dump(rec, open(os.path.join(base, 'composite_manifest_v2c.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    mean = lambda k, f: round(float(np.mean([s[k][f] for s in stats])), 3)
    summ = {k: mean(k, f) for k in ('rim_v1', 'rim_v2b', 'rim_v2c') for f in ('mean',)}
    summ.update({k + '_share': mean(k, 'share_over_5') for k in ('rim_v1', 'rim_v2b', 'rim_v2c')})
    summ.update({k + '_' + f: mean(k, f) for k in ('rough_v1', 'rough_v2b', 'rough_v2c') for f in ('all', 'top')})
    json.dump({'lead': a.lead, 'n': len(stats), 'summary': summ, 'items': stats},
              open(os.path.join(base, 'stats_v1_v2b_v2c.json'), 'w', encoding='utf-8'), indent=1)
    print(summ)


if __name__ == '__main__':
    main()
