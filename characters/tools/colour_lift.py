r"""Key-light translation of a garment colour to the approved pick's (JAY-16). ComfyUI venv python (numpy, Pillow, scipy):
    D:\studio_media\envs\comfy\python.exe -I -X utf8 colour_lift.py <hollis|mosh> <in.png> [--outdir DIR]

When to use it instead of colour_fix.py: colour_fix.py maps the garment's MEDIAN and spread to the pick's. Hollis's cardigan median is a
shadow tone, so on her it darkens a cardigan that was already too dark (seen on the landscape lying pose: dE 10.6 -> 11.9). This tool
moves the KEY-LIGHT tone (median of the lightest third of garment pixels, the quantity the palette check scores) onto the pick's key-light
tone with one translation in Lab (same shift for every garment pixel), so the painted shading structure is kept.
Only garment pixels change: the palette_check hue/saturation/value mask (looser saturation floor so shaded folds are included), closed,
big connected pieces only, grown a little and feathered. Nothing is overwritten: output is <name>__pn.png next to the input (or in
--outdir), and one line per image (input/output SHA-256, before/after key-light tones, dE and hue difference) is appended to
sheets/palette_norm.jsonl. It refuses to write if the result is not closer to the pick than the input was.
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
import colour_fix as cf  # noqa: E402  (lab_to_rgb)
import palette_check as pc  # noqa: E402

ROOT = r"D:\youtube_channel\characters"
LOOSE_S = {"hollis": 0.18, "mosh": 0.30}  # saturation floors a little below palette_check so shaded folds are included


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def key_lab(a, m):
    px = a[m]
    L = pc.lab(px)[0]
    hi = np.quantile(L, 2 / 3)
    lit = np.median(px[L >= hi], axis=0)
    return pc.lab(lit)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=list(pc.MASKS))
    ap.add_argument("files", nargs="+")
    ap.add_argument("--outdir", default=None)
    a = ap.parse_args()
    spec = dict(pc.MASKS[a.who])
    ref_path = glob.glob(rf"{ROOT}\{a.who}\approved_pick\*.png")[0]
    ref_stats = pc.garment_stats(ref_path, spec)
    ref_lab = pc.lab(ref_stats["lit"])
    loose = dict(spec, smin=min(spec["smin"], LOOSE_S[a.who]))
    for f in a.files:
        arr, m0 = pc._mask_pixels(f, spec)
        _, mloose = pc._mask_pixels(f, loose)
        img_lab = key_lab(arr, m0)
        delta = ref_lab - img_lab
        # closed, large pieces only, grown and feathered
        m = Image.fromarray((mloose * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
        m = np.asarray(m) > 127
        lbl, n = ndimage.label(m)
        if n:
            sizes = ndimage.sum(m, lbl, index=np.arange(1, n + 1))
            m = np.isin(lbl, 1 + np.flatnonzero(sizes >= 0.08 * sizes.max()))
        w = ndimage.gaussian_filter(ndimage.binary_dilation(m, iterations=2).astype(float), 1.5)
        lab = pc.lab(arr)  # (3,H,W)
        L2, A2, B2 = lab[0] + delta[0], lab[1] + delta[1], lab[2] + delta[2]
        new = cf.lab_to_rgb(L2, A2, B2)
        out = arr * (1 - w[..., None]) + new * w[..., None]
        outdir = a.outdir or os.path.dirname(f)
        os.makedirs(outdir, exist_ok=True)
        dst = os.path.join(outdir, os.path.splitext(os.path.basename(f))[0] + "__pn.png")
        before = pc.compare(pc.garment_stats(f, spec), ref_stats)
        tmp = dst + ".tmp.png"
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(tmp)
        after = pc.compare(pc.garment_stats(tmp, spec), ref_stats)
        if after is None or after["dE_lit"] >= before["dE_lit"]:
            os.remove(tmp)
            sys.exit(f"{os.path.basename(f)}: result not closer to the pick (dE {before['dE_lit']:.1f} -> {after['dE_lit'] if after else None}); nothing written")
        os.replace(tmp, dst)
        rec = dict(tool="colour_lift.py", lead=a.who, input=os.path.basename(f), input_sha256=sha(f), output=os.path.basename(dst), output_sha256=sha(dst),
                   key_light_before=pc.hexof(pc.garment_stats(f, spec)["lit"]), key_light_after=pc.hexof(pc.garment_stats(dst, spec)["lit"]), key_light_pick=pc.hexof(ref_stats["lit"]),
                   dE_before=round(before["dE_lit"], 2), dE_after=round(after["dE_lit"], 2), dh_before=round(before["dh"], 2), dh_after=round(after["dh"], 2), lab_shift=[round(float(x), 2) for x in delta])
        log = rf"{ROOT}\{a.who}\sheets\palette_norm.jsonl"
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"{os.path.basename(f)}: dE_lit {before['dE_lit']:.1f} -> {after['dE_lit']:.1f}, dh {before['dh']:.1f} -> {after['dh']:.1f}  {rec['key_light_before']} -> {rec['key_light_after']} (pick {rec['key_light_pick']})")


if __name__ == "__main__":
    main()
