r"""Palette drift check: garment colour of every sheet image vs the user-approved pick.

Usage (ComfyUI venv has numpy + Pillow):
    D:\studio_media\envs\comfy\python.exe -I palette_check.py <hollis|mosh> [--sub sheets] [--thr-lit 8] [--thr-hue 6]

How it works
- Picks the garment pixels with a hue/saturation/value mask (the garment is the largest locked colour:
  Mosh's hoodie, Hollis's cardigan).
- Reports three things against the approved pick, all in CIE Lab (D65):
    dE_lit  = colour distance of the KEY-LIGHT TONE (median of the lightest third of garment pixels).
              This is the main check. It does not depend on how much of the garment is in shadow or in frame.
    dh      = hue-angle difference of the median garment colour, in degrees. Catches the emerald/teal and
              neon-yellow shifts that dE alone can hide.
    dE_med  = distance of the plain median (kept for reference only: it mixes colour with shading and crop,
              which is why close-ups of a shaded garment used to look like false drift).
- flag DRIFT if dE_lit > --thr-lit or |dh| > --thr-hue.

Version history
- v1 (JAY-16, first pass): flagged on dE_med only. That over-flagged Hollis close-ups (flat lighting, no shaded
  cardigan in frame) and rewarded re-rolls that were too dark and too blue. Replaced by this v2 on 2026-11-30.
Status: PROVISIONAL until the thresholds are written into each Character Bible. The reference colour comes from
the approved pick itself, not from by-eye hex codes, so it measures what the user actually approved.
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image

# hue range in degrees, min saturation, min value
MASKS = {
    "mosh": dict(name="hoodie", hue=(35, 60), smin=0.45, vmin=0.45),
    "hollis": dict(name="cardigan", hue=(90, 170), smin=0.25, vmin=0.10),
}


def hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    ds = np.where(d == 0, 1, d)
    h = np.where(mx == r, ((g - b) / ds) % 6, np.where(mx == g, (b - r) / ds + 2, (r - g) / ds + 4)) * 60
    s = np.where(mx > 0, d / np.where(mx == 0, 1, mx), 0)
    return h, s, mx


def lab(rgb01):
    a = np.where(rgb01 <= 0.04045, rgb01 / 12.92, ((rgb01 + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])])


def _mask_pixels(path, spec):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) / 255.0
    h, s, v = hsv(a)
    m = (h >= spec["hue"][0]) & (h <= spec["hue"][1]) & (s >= spec["smin"]) & (v >= spec["vmin"])
    return a, m


def garment(path, spec):
    """v1 API (kept for reroll_sheets.py): (median RGB 0..1 or None, mask area fraction)."""
    a, m = _mask_pixels(path, spec)
    if m.sum() < 500:
        return None, m.mean()
    return np.median(a[m], axis=0), m.mean()


def garment_stats(path, spec):
    """v2: median, key-light (lightest-third median) and shade (darkest-third median) colours, plus area."""
    a, m = _mask_pixels(path, spec)
    if m.sum() < 500:
        return None
    px = a[m]
    L = lab(px)[0]
    lo, hi = np.quantile(L, [1 / 3, 2 / 3])
    med = np.median(px, axis=0)
    lit = np.median(px[L >= hi], axis=0)
    shade = np.median(px[L <= lo], axis=0)
    lm = lab(med)
    return dict(median=med, lit=lit, shade=shade, area=float(m.mean()), hue=float(np.degrees(np.arctan2(lm[2], lm[1])) % 360), chroma=float(np.hypot(lm[1], lm[2])))


def compare(st, ref):
    """-> dict(dE_lit, dE_med, dh, chroma) of image stats vs reference stats (None if no garment)."""
    if st is None:
        return None
    dh = (st["hue"] - ref["hue"] + 180) % 360 - 180
    return dict(
        dE_lit=float(np.linalg.norm(lab(st["lit"]) - lab(ref["lit"]))),
        dE_med=float(np.linalg.norm(lab(st["median"]) - lab(ref["median"]))),
        dh=float(dh),
        chroma=st["chroma"],
    )


def verdict(c, thr_lit=8.0, thr_hue=6.0):
    if c is None:
        return "NO-GARMENT"
    return "DRIFT" if (c["dE_lit"] > thr_lit or abs(c["dh"]) > thr_hue) else ""


def hexof(rgb):
    return "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in rgb)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lead", choices=MASKS)
    ap.add_argument("--sub", default="sheets")
    ap.add_argument("--thr-lit", type=float, default=8.0)
    ap.add_argument("--thr-hue", type=float, default=6.0)
    a = ap.parse_args()
    base = rf"D:\youtube_channel\characters\{a.lead}"
    spec = MASKS[a.lead]
    pick = glob.glob(rf"{base}\approved_pick\*.png")[0]
    ref = garment_stats(pick, spec)
    print(f"{a.lead} {spec['name']} in approved pick: median {hexof(ref['median'])}  key-light {hexof(ref['lit'])}  shade {hexof(ref['shade'])}  hue {ref['hue']:.0f} deg  chroma {ref['chroma']:.0f}  (area {ref['area']:.0%})")
    print(f"flag DRIFT if dE_lit > {a.thr_lit} or |dh| > {a.thr_hue} deg   [PROVISIONAL]")
    print(f"{'image':46s} {'lit':8s} {'area':>5s} {'dE_lit':>7s} {'dh':>6s} {'dE_med':>7s}  flag")
    bad = 0
    n = 0
    for f in sorted(glob.glob(rf"{base}\{a.sub}\*.png")):
        st = garment_stats(f, spec)
        name = os.path.basename(f)
        c = compare(st, ref)
        if c is None:
            print(f"{name:46s} {'-':8s} {'-':>5s} {'-':>7s} {'-':>6s} {'-':>7s}  NO-GARMENT-PIXELS")
            continue
        fl = verdict(c, a.thr_lit, a.thr_hue)
        bad += bool(fl)
        n += 1
        print(f"{name:46s} {hexof(st['lit']):8s} {st['area']:5.0%} {c['dE_lit']:7.1f} {c['dh']:6.1f} {c['dE_med']:7.1f}  {fl}")
    print(f"flagged: {bad} of {n}")
