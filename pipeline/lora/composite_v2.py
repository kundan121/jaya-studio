r"""JAY-168 (Art Director sign-off 11 Dec 2026): re-cut the LoRA composites with a de-fringe step, into NEW folders.
v1 (composite.py) pasted the source pixels with the BiRefNet alpha. The 1-2 px edge pixels of a Bible view already
contain the light grey sheet background (it is mixed into their colour), so compositing them with alpha mixed the grey
in a second time: a light rim around the character, which Mosh's LoRA learned (JAY-168, 11 Dec).

v2, per view, with the SAME BiRefNet matte (mattes\<view>.png from v1), the same backgrounds, background order and
contact shadow as v1 (so every v2 file pairs one-to-one with a v1 file):
  1. colour decontamination: every pixel outside the matte core (core = hard matte eroded by CORE_PX) takes the colour
     of the nearest core pixel (the character's own outline / fur colour), so no sheet grey is carried over.
  2. matte erosion by ERODE_PX px (grey-level min filter), then outside the core the alpha is capped at the physical
     alpha of the source pixel against the known sheet grey. The matte edge is NOT blurred.
  3. composite F over the background with the eroded matte.
Nothing in dataset\, mattes\ or composite_manifest.json is changed. Originals (__plain) are copied unchanged.
Outputs: D:\studio_media\lora\<lead>\dataset_<suffix>\ (+ .txt captions), composite_manifest_<suffix>.json
  dataset_v2  = first cut (colour pull + erosion only), kept for the record, superseded;
  dataset_v2b = this method (adds the alpha cap), the set submitted for the Art Director's review on JAY-168.
Run: D:\studio_media\envs\comfy\python.exe -I composite_v2.py --erode 1 --leads mosh,hollis --suffix v2b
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

OUT = r'D:\studio_media\lora'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from composite import cover_crop, shadow  # noqa: E402  (same helpers as v1)

CORE_PX = 2    # core = hard matte (a > 0.5) eroded by this many px; the outline sits 2-3 px in (measured 11 Dec)
PHYS_MIN_DIFF = 30.0  # RGB distance between pulled colour and sheet grey below which the alpha cap is not applied


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def defringe(img, alpha, grey, erode_px):
    """img: PIL RGB Bible view on its grey sheet; alpha: PIL L matte; grey: sheet background RGB.
    Returns (foreground colour float HxWx3, eroded alpha float HxW in 0..1)."""
    I = np.asarray(img, dtype=np.float64)
    a0 = np.asarray(alpha, dtype=np.float64) / 255.0
    hard = a0 > 0.5
    core = ndimage.distance_transform_edt(hard) > CORE_PX
    g = np.asarray(grey, dtype=np.float64)
    dist, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    F = I[iy, ix]  # nearest core colour everywhere (inside the core it is the pixel itself)
    a1 = ndimage.grey_erosion(a0, size=(2 * erode_px + 1, 2 * erode_px + 1)) if erode_px > 0 else a0
    # alpha cap from the known sheet grey B: the source pixel I = a*F + (1-a)*B, so a_phys = (I-B).(F-B)/|F-B|^2.
    # Outside the core the alpha may not exceed what the source pixel supports; this keeps BiRefNet from pasting grey-mixed
    # pixels (thin fur spikes, tail wisps) at too high an alpha. Skipped where F is too close to B to tell (light parts).
    d = F - g
    n2 = (d * d).sum(-1)
    a_phys = np.clip(((I - g) * d).sum(-1) / np.maximum(n2, 1.0), 0.0, 1.0)
    cap = ~core & (n2 >= PHYS_MIN_DIFF ** 2)
    a1 = np.where(cap, np.minimum(a1, a_phys), a1)
    return F, a1


def composite_v2(img, alpha, grey, bg, erode_px):
    F, a1 = defringe(img, alpha, grey, erode_px)
    B = np.asarray(bg, dtype=np.float64)
    out = F * a1[..., None] + B * (1.0 - a1[..., None])
    return Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)), a1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--erode', type=int, default=1)
    ap.add_argument('--leads', default='mosh,hollis')
    ap.add_argument('--suffix', default='v2', help='output folder dataset_<suffix>; must not exist yet')
    args = ap.parse_args()
    for lead in args.leads.split(','):
        v1 = json.load(open(os.path.join(OUT, lead, 'composite_manifest.json'), encoding='utf-8'))
        ds = os.path.join(OUT, lead, f'dataset_{args.suffix}')
        if os.path.exists(ds):
            sys.exit(f'{ds} already exists: not overwriting')
        os.makedirs(ds)
        rec = {k: v1[k] for k in ('lead', 'trigger', 'source_manifest', 'source_manifest_sha256', 'backgrounds')}
        rec.update({'method': __doc__.strip().splitlines()[0], 'derived_from': os.path.join(OUT, lead, 'composite_manifest.json'),
                    'derived_from_sha256': sha(os.path.join(OUT, lead, 'composite_manifest.json')),
                    'defringe': {'core_px': CORE_PX, 'alpha_cap': 'physical alpha vs sheet grey', 'phys_min_diff': PHYS_MIN_DIFF,'erode_px': args.erode, 'blur': 'none'}, 'items': []})
        for it in v1['items']:
            if it['kind'] == 'original':
                dst = os.path.join(ds, os.path.basename(it['file']))
                shutil.copyfile(it['file'], dst)
                shutil.copyfile(it['file'][:-4] + '.txt', dst[:-4] + '.txt')
                rec['items'].append({**it, 'file': dst, 'sha256': sha(dst), 'v1_file': it['file']})
                continue
            if it['kind'] != 'composite':
                rec['items'].append(it)
                continue
            if sha(it['file']) != it['sha256']:
                sys.exit(f"{it['file']}: v1 checksum differs from its manifest")
            img = Image.open(it['source']).convert('RGB')
            al = Image.open(it['matte']).convert('L')
            k = it['background']
            bg = cover_crop(Image.open(v1['backgrounds'][k]['file']).convert('RGB'), img.size)
            # v1 decided "full" from the manifest group (turn/pose); reproduce it from v1's own pixels instead of guessing
            full = _v1_full(it, img, al, bg)
            if not full:
                bg = bg.filter(ImageFilter.GaussianBlur(4))
            else:
                bg = Image.composite(Image.new('RGB', img.size, (0, 0, 0)), bg, shadow(img.size, al))
            comp, _ = composite_v2(img, al, it['grey_bg_rgb'], bg, args.erode)
            dst = os.path.join(ds, os.path.basename(it['file']))
            comp.save(dst)
            shutil.copyfile(it['file'][:-4] + '.txt', dst[:-4] + '.txt')
            rec['items'].append({**it, 'file': dst, 'sha256': sha(dst), 'v1_file': it['file'], 'v1_sha256': it['sha256'], 'shadow': full})
            print(lead, os.path.basename(dst), flush=True)
        mp = os.path.join(OUT, lead, f'composite_manifest_{args.suffix}.json')
        json.dump(rec, open(mp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        n = {kk: sum(1 for x in rec['items'] if x['kind'] == kk) for kk in ('original', 'composite', 'no_composite', 'matte_rejected')}
        print(lead, n, mp, flush=True)


def _v1_full(it, img, al, bg):
    """Was the v1 background blurred (close-up) or shadowed (full body)? Rebuild both v1 variants and keep the one that
    reproduces the v1 file exactly."""
    v1 = np.asarray(Image.open(it['file']).convert('RGB'))
    shad = Image.composite(img, Image.composite(Image.new('RGB', img.size, (0, 0, 0)), bg, shadow(img.size, al)), al)
    if np.array_equal(np.asarray(shad), v1):
        return True
    blur = Image.composite(img, bg.filter(ImageFilter.GaussianBlur(4)), al)
    if np.array_equal(np.asarray(blur), v1):
        return False
    sys.exit(f"{it['file']}: cannot reproduce the v1 composite (neither variant matches); stopping")


if __name__ == '__main__':
    main()
