r"""Garment palette normalisation for model-sheet images (JAY-16).  ComfyUI venv python (numpy + Pillow):
    D:\studio_media\envs\comfy\python.exe -I colour_fix.py <hollis|mosh> <in.png> [<in2.png> ...] [--outdir DIR]

Why: Qwen-Image-Edit-2511 sometimes renders the locked garment colour brighter or more saturated than the user-approved
pick (worst on Mosh: neon yellow hoodie in some views). Re-rolling is a coin flip, so the sheet images that are otherwise
good are colour-normalised instead. Only the garment pixels are touched: the garment is found with a hue/saturation mask
(slightly looser than palette_check so shaded folds are included), grown a little and feathered, then its Lab colour
statistics (median, and the 10-90 % spread of L) are mapped to those of the approved pick.
    x' = ref_med_x + (x - img_med_x) * k_x     for x in L, a, b
    k_x = clamp(ref_spread_x / img_spread_x)   spread = 10-90 % range; clamp L 0.6-1.4, a and b 0.3-1.2
(the a/b spread is compressed too, otherwise the original's orange-yellow shading survives as salmon-pink folds).
Only garment-coloured pixels change: big connected pieces only, and a chroma gate relative to the pick's garment chroma.
Images already within the palette_check spec are skipped (--force overrides), because props that share the garment hue
(cardboard box, banana peel) would be dragged along. Nothing is overwritten: output is <name>__pn.png next to the input (or in --outdir) and one line per image goes to
sheets/palette_norm.jsonl with the input/output SHA-256, the before/after garment stats and the settings.
"""
import argparse
import glob
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402

# looser than palette_check.MASKS so shaded folds are caught too
LOOSE = {
    "mosh": dict(hue=(28, 66), smin=0.30, vmin=0.30),
    "hollis": dict(hue=(85, 175), smin=0.18, vmin=0.06),
}


def lab_to_rgb(L, a, b):
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def finv(t):
        return np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)

    X, Y, Z = finv(fx) * 0.95047, finv(fy), finv(fz) * 1.08883
    m = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])
    lin = np.stack([X, Y, Z], -1) @ m.T
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def mask_of(a, spec, ref_chroma=None):
    """-> (feathered weight 0..1, hard bool mask). Hue/sat/value mask, only the big connected garment pieces, and only
    pixels whose Lab chroma is garment-like (so cream fur, whites and greys that happen to fall in the hue band are left alone)."""
    h, s, v = pc.hsv(a)
    m = (h >= spec["hue"][0]) & (h <= spec["hue"][1]) & (s >= spec["smin"]) & (v >= spec["vmin"])
    if ref_chroma is not None:
        lab = pc.lab(a)
        c = np.hypot(lab[1], lab[2])
        gate = np.clip((c - 0.45 * ref_chroma) / (0.25 * ref_chroma), 0, 1)
    else:
        gate = np.ones(m.shape)
    m = m & (gate > 0.5)
    img = Image.fromarray((m * 255).astype(np.uint8))
    img = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))  # close small holes
    m = np.asarray(img) > 127
    lbl, n = ndimage.label(m)
    if n:
        sizes = ndimage.sum(m, lbl, index=np.arange(1, n + 1))
        keep = np.isin(lbl, 1 + np.flatnonzero(sizes >= 0.08 * sizes.max()))  # drop small stray patches (e.g. cheek fur)
        m = keep
    img = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))  # grow 1 px: antialiased edge
    soft = np.asarray(img.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float64) / 255.0
    soft = soft * gate  # smooth chroma gate on top of the feathered mask
    return soft, m


def ref_stats(who):
    pick = glob.glob(rf"D:\youtube_channel\characters\{who}\approved_pick\*.png")[0]
    a = np.asarray(Image.open(pick).convert("RGB"), dtype=np.float64) / 255.0
    pst = pc.garment_stats(pick, pc.MASKS[who])
    ref_c = pst["chroma"]
    _, hard = mask_of(a, LOOSE[who], ref_c)
    px = pc.lab(a[hard])  # (3, N)
    sp = np.quantile(px, 0.9, axis=1) - np.quantile(px, 0.1, axis=1)
    return dict(med=np.median(px, axis=1), spread=sp, chroma=ref_c)


def fix(who, src, dst, ref):
    a = np.asarray(Image.open(src).convert("RGB"), dtype=np.float64) / 255.0
    soft, hard = mask_of(a, LOOSE[who], ref["chroma"])
    if hard.sum() < 500:
        return None
    lab = pc.lab(a)  # (3, H, W)
    sel = lab[:, hard]
    med = np.median(sel, axis=1)
    sp = np.maximum(np.quantile(sel, 0.9, axis=1) - np.quantile(sel, 0.1, axis=1), 1e-3)
    k = np.clip(ref["spread"] / sp, [0.6, 0.3, 0.3], [1.4, 1.2, 1.2])  # per channel: L, a, b
    L2 = ref["med"][0] + (lab[0] - med[0]) * k[0]
    a2 = ref["med"][1] + (lab[1] - med[1]) * k[1]
    b2 = ref["med"][2] + (lab[2] - med[2]) * k[2]
    rgb2 = lab_to_rgb(L2, a2, b2)
    out = a * (1 - soft[..., None]) + rgb2 * soft[..., None]
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(dst)
    return dict(k_LAB=[round(float(x), 3) for x in k], shift_Lab=[round(float(x), 1) for x in (ref["med"] - med)], garment_px=int(hard.sum()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--force", action="store_true", help="also process images that are already within spec")
    a = ap.parse_args()
    ref = ref_stats(a.who)
    spec = pc.MASKS[a.who]
    pick = glob.glob(rf"D:\youtube_channel\characters\{a.who}\approved_pick\*.png")[0]
    pst = pc.garment_stats(pick, spec)
    logp = os.path.join(a.outdir, "palette_norm.jsonl") if a.outdir else rf"D:\youtube_channel\characters\{a.who}\sheets\palette_norm.jsonl"
    os.makedirs(os.path.dirname(logp), exist_ok=True)
    for f in a.files:
        d = a.outdir or os.path.dirname(f)
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, os.path.basename(f)[:-4] + "__pn.png")
        before = pc.compare(pc.garment_stats(f, spec), pst)
        if before is not None and not pc.verdict(before) and not a.force:
            print(f"{os.path.basename(f)}: already in spec (dE_lit {before['dE_lit']:.1f}, dh {before['dh']:.1f}), skipped")  # props sharing the garment hue (box, banana) would be dragged along
            continue
        info = fix(a.who, f, dst, ref)
        if info is None:
            print("no garment found:", f)
            continue
        after = pc.compare(pc.garment_stats(dst, spec), pst)
        row = dict(tool="colour_fix.py v1", who=a.who, input=os.path.basename(f), input_sha256=sha(f), output=os.path.basename(dst), output_sha256=sha(dst), before={k: round(v, 1) for k, v in before.items()}, after={k: round(v, 1) for k, v in after.items()}, **info)
        with open(logp, "a", encoding="utf-8") as lg:
            lg.write(json.dumps(row) + "\n")
        print(f"{os.path.basename(f)}: dE_lit {before['dE_lit']:.1f} -> {after['dE_lit']:.1f}, dh {before['dh']:.1f} -> {after['dh']:.1f}   {pc.hexof(pc.garment_stats(f, spec)['lit'])} -> {pc.hexof(pc.garment_stats(dst, spec)['lit'])}")
