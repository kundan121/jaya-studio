r"""JAY-168: test fixes for the stair-stepped cream ear rim in v2b (Art Director comment 8ff0f0d1).
Variants on one composite, top (ear) crop at 6x: v1 | v2b | A (exempt pixels keep v1 alpha, colour decontaminated) |
B (soft cap: cap weight ramps 0->1 as |F - grey| goes LO->HI, no on/off switch) and their alphas.
Run: D:\studio_media\envs\comfy\python.exe -I ear_fix_test.py <lead> <composite basename> <out.png>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import composite_v2 as c2
from composite import cover_crop, shadow
from contact_defringe import points

LO, HI = 30.0, 60.0


def defringe_variant(img, alpha, grey, erode_px, mode):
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
    capped = np.minimum(ae, a_phys)
    if mode == 'A':
        ex = ~core & (n2 < c2.PHYS_MIN_DIFF ** 2)
        a1 = np.where(ex, a0, np.where(~core, capped, ae))
    elif mode == 'B':
        w = np.clip((np.sqrt(n2) - LO) / (HI - LO), 0.0, 1.0)
        a1 = np.where(~core, ae * (1 - w) + capped * w, ae)
    else:
        raise ValueError(mode)
    return F, a1


def build(it, bgs, mode, erode_px=1):
    img = Image.open(it['source']).convert('RGB'); al = Image.open(it['matte']).convert('L')
    bg = cover_crop(Image.open(bgs[it['background']]['file']).convert('RGB'), img.size)
    if it['shadow']:
        bg = Image.composite(Image.new('RGB', img.size, (0, 0, 0)), bg, shadow(img.size, al))
    else:
        bg = bg.filter(ImageFilter.GaussianBlur(4))
    F, a1 = defringe_variant(img, al, it['grey_bg_rgb'], erode_px, mode)
    B = np.asarray(bg, dtype=np.float64)
    out = F * a1[..., None] + B * (1 - a1[..., None])
    return Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)), a1


def main():
    lead, name, outp = sys.argv[1:4]
    man = json.load(open(rf'D:\studio_media\lora\{lead}\composite_manifest_v2b.json', encoding='utf-8'))
    it = next(i for i in man['items'] if os.path.basename(i['file']) == name)
    a0 = np.asarray(Image.open(it['matte']).convert('L'), dtype=np.float64) / 255
    _, a2b = c2.defringe(Image.open(it['source']).convert('RGB'), Image.open(it['matte']).convert('L'), it['grey_bg_rgb'], 1)
    A, aA = build(it, man['backgrounds'], 'A')
    Bm, aB = build(it, man['backgrounds'], 'B')
    toim = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGB')
    ims = [Image.open(it['v1_file']).convert('RGB'), Image.open(it['file']).convert('RGB'), A, Bm, toim(a0), toim(a2b), toim(aA), toim(aB)]
    labels = ['v1', 'v2b', 'A v1-alpha', 'B soft cap', 'alpha v1', 'alpha v2b', 'alpha A', 'alpha B']
    R, Z = 20, 6; T = 2 * R * Z
    P = points(a0 > .5)[:3]
    sh = Image.new('RGB', (8 * (T + 6), len(P) * (T + 20)), 'white'); dr = ImageDraw.Draw(sh)
    for r, (y, x) in enumerate(P):
        for c, im in enumerate(ims):
            sh.paste(im.crop((x - R, y - R, x + R, y + R)).resize((T, T), Image.NEAREST), (c * (T + 6), r * (T + 20) + 18))
            dr.text((c * (T + 6) + 2, r * (T + 20) + 2), labels[c], fill='black')
    sh.save(outp)
    print('saved', outp)


if __name__ == '__main__':
    main()
