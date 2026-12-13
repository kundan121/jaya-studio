r"""JAY-9 LoRA training set: cut each v1.0 Bible view out of its grey background (BiRefNet) and place it on two of
the generated backgrounds (owner card 7df1577a, 7 Dec 2026). The character pixels are not changed: no recolouring,
no resizing, same framing as the Bible view. Full-body views get a soft contact shadow.

Run in the musubi venv (has timm/kornia): D:\studio_media\envs\musubi\Scripts\python.exe -I composite.py
Inputs : characters\<lead>\training_manifest.json (41 v1.0 views per lead), D:\studio_media\output\mr8190\jay9_lora_bg\*.png
Outputs: D:\studio_media\lora\<lead>\dataset\  original views + composites, each with a .txt caption
         D:\studio_media\lora\<lead>\mattes\    alpha mattes (PNG)
         D:\studio_media\lora\<lead>\composite_manifest.json  (sha256, source, background, matte coverage)
Matte check: at most 400 solid character pixels may be cut away (coverage(); a cut-off ear, tail tip or hand is
caught, a floor shadow is not). A view that fails it gets no composites, only its original.
"""
import glob
import hashlib
import json
import os
import random
import re
import shutil
import sys

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFilter

CH = r'D:\youtube_channel\characters'
BG_DIR = r'D:\studio_media\output\mr8190\jay9_lora_bg'
OUT = r'D:\studio_media\lora'
BIREFNET = r'D:\studio_media\models\birefnet'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_backgrounds import SCENES  # noqa: E402

PER_VIEW = 2
SOLID_MAX = 400  # matte check: at most this many solid (not thin) character pixels may be cut away
FG_DIFF = 20  # a pixel is clearly not background when it differs from the grey by more than this (max over RGB)
TEX = 6.0     # local (5x5) luminance std above which a pixel is detail, not a smooth shadow or gradient
NO_COMPOSITE = ('pose_09_sitting', 'pose_10_lying')  # need a chair / a floor contact: composites float; keep originals only


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_birefnet():
    from transformers import AutoModelForImageSegmentation
    m = AutoModelForImageSegmentation.from_pretrained(BIREFNET, trust_remote_code=True, local_files_only=True)
    return m.to('cuda').eval().half()


@torch.no_grad()
def matte(model, img):
    x = img.convert('RGB').resize((1024, 1024), Image.BICUBIC)
    t = torch.from_numpy(np.asarray(x).astype(np.float32) / 255.0).permute(2, 0, 1)
    t = (t - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor([0.229, 0.224, 0.225])[:, None, None]
    pred = model(t[None].to('cuda').half())[-1].sigmoid()[0, 0].float().cpu().numpy()
    return Image.fromarray((pred * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)


def coverage(img, alpha):
    """Share of the character's detail that the matte keeps. Soft floor shadows and background gradients on the
    sheets are smooth, so only *textured* non-grey pixels count (fur, outlines, markings: local luminance std > TEX),
    and the 2-px antialiased rim right outside the matte is ignored (test on 8 Dec 2026: the plain non-grey count
    flagged Mosh's floor shadow as 6-7 % 'lost' although the character was whole)."""
    from scipy import ndimage
    a = np.asarray(img.convert('RGB')).astype(float)
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bg = np.median(border, 0)
    lum = a.mean(-1)
    m = ndimage.uniform_filter(lum, 5)
    std = np.sqrt(np.maximum(ndimage.uniform_filter(lum * lum, 5) - m * m, 0))
    fg = (np.abs(a - bg).max(-1) > FG_DIFF) & (std > TEX)
    fg[:3], fg[-3:], fg[:, :3], fg[:, -3:] = False, False, False, False
    kept = np.asarray(alpha) > 127
    rim = ndimage.distance_transform_edt(~kept) <= 2
    lost = fg & ~kept & ~rim
    # thin lost structures (the outline of a floor shadow, single fur wisps) are removed by an opening; a cut-off ear,
    # hand or tail tip is a solid patch and survives it
    solid = ndimage.binary_opening(lost, structure=np.ones((3, 3)), iterations=1)
    # floor shadows sit at the bottom of the figure and have the same colour as Mosh's grey fur, so lost pixels in the
    # lowest 10 % of the matte's height are not counted here; feet are checked by eye on the matte contact sheet
    ys = np.nonzero(kept)[0]
    if len(ys):
        solid[int(ys.max() - 0.10 * (ys.max() - ys.min())):] = False
    return int(solid.sum()), int(lost.sum()), [int(v) for v in bg]


def cover_crop(bg, size):
    w, h = size
    s = max(w / bg.width, h / bg.height)
    r = bg.resize((max(w, round(bg.width * s)), max(h, round(bg.height * s))), Image.LANCZOS)
    x0, y0 = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((x0, y0, x0 + w, y0 + h))


def shadow(size, alpha):
    a = np.asarray(alpha) > 127
    ys, xs = np.nonzero(a)
    sh = Image.new('L', size, 0)
    if len(ys):
        y1, x0, x1 = float(ys.max()), float(xs.min()), float(xs.max())
        w = float(x1 - x0) * 0.55
        cx = float(x0 + x1) / 2
        ImageDraw.Draw(sh).ellipse((cx - w / 2, y1 - w * 0.06, cx + w / 2, y1 + w * 0.06), fill=110)
        sh = sh.filter(ImageFilter.GaussianBlur(max(4, w * 0.04)))
    return sh


def main():
    bgs = {}
    for k in SCENES:
        f = sorted(glob.glob(os.path.join(BG_DIR, f'{k}_s*.png')))
        if not f:
            sys.exit(f'background {k} missing in {BG_DIR}')
        bgs[k] = f[-1]
    model = load_birefnet()
    for lead in ('hollis', 'mosh'):
        man = json.load(open(os.path.join(CH, lead, 'training_manifest.json'), encoding='utf-8'))
        ds = os.path.join(OUT, lead, 'dataset')
        mt = os.path.join(OUT, lead, 'mattes')
        os.makedirs(ds, exist_ok=True)
        os.makedirs(mt, exist_ok=True)
        rng = random.Random(f'jay9-{lead}')
        order = list(bgs)
        rng.shuffle(order)
        cyc = 0
        rec = {'lead': lead, 'trigger': man['trigger'], 'source_manifest': os.path.join(CH, lead, 'training_manifest.json'),
               'source_manifest_sha256': sha(os.path.join(CH, lead, 'training_manifest.json')), 'backgrounds': {k: {'file': v, 'sha256': sha(v)} for k, v in bgs.items()},
               'method': __doc__.strip().splitlines()[0], 'items': []}
        for it in man['images']:
            src = os.path.join(CH, lead, it['file'])
            if sha(src) != it['sha256']:
                sys.exit(f'{src}: checksum differs from the manifest')
            img = Image.open(src).convert('RGB')
            stem = it['view']
            dst = os.path.join(ds, f'{stem}__plain.png')
            shutil.copyfile(src, dst)
            open(dst[:-4] + '.txt', 'w', encoding='utf-8').write(it['caption'])
            rec['items'].append({'view': stem, 'kind': 'original', 'file': dst, 'sha256': sha(dst), 'caption': it['caption'], 'source': src})
            if stem.startswith(NO_COMPOSITE):
                rec['items'].append({'view': stem, 'kind': 'no_composite', 'reason': 'pose needs a chair or floor contact'})
                continue
            al = matte(model, img)
            al.save(os.path.join(mt, f'{stem}.png'))
            cov, lost, bgcol = coverage(img, al)  # cov = solid lost pixels (see coverage())
            ok = cov <= SOLID_MAX
            print(lead, stem, 'matte solid lost px', cov, 'thin lost px', lost, 'OK' if ok else 'REJECTED', flush=True)
            if not ok:
                rec['items'].append({'view': stem, 'kind': 'matte_rejected', 'solid_lost_px': cov, 'lost_px': lost})
                continue
            full = it['group'] in ('turn', 'pose')
            for _ in range(PER_VIEW):
                k = order[cyc % len(order)]
                cyc += 1
                bg = cover_crop(Image.open(bgs[k]).convert('RGB'), img.size)
                if not full:  # close-ups: a soft background reads as depth of field
                    bg = bg.filter(ImageFilter.GaussianBlur(4))
                if full:
                    bg = Image.composite(Image.new('RGB', img.size, (0, 0, 0)), bg, shadow(img.size, al))
                comp = Image.composite(img, bg, al)
                cap = re.sub(r'plain grey background$', SCENES[k][0], it['caption'])
                dst = os.path.join(ds, f'{stem}__{k}.png')
                comp.save(dst)
                open(dst[:-4] + '.txt', 'w', encoding='utf-8').write(cap)
                rec['items'].append({'view': stem, 'kind': 'composite', 'background': k, 'file': dst, 'sha256': sha(dst), 'caption': cap,
                                     'source': src, 'matte': os.path.join(mt, f'{stem}.png'), 'matte_solid_lost_px': cov, 'grey_bg_rgb': bgcol})
        json.dump(rec, open(os.path.join(OUT, lead, 'composite_manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        n = {k: sum(1 for x in rec['items'] if x['kind'] == k) for k in ('original', 'composite', 'matte_rejected')}
        print(lead, n, flush=True)


if __name__ == '__main__':
    main()
