r"""Measure a lead's locked palette from the user-approved pick (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I palette_extract.py <hollis|mosh> [--k 9]

K-means in Lab on the foreground pixels of the approved pick (background removed by distance to the border colour),
then each cluster is reported as hex, share of foreground, and the Lab value. The Art Director names/merges the clusters
into the <= 6 locked palette colours; this script only supplies the measurements, so no hex code is chosen by eye.
Seeded (fixed) so the numbers are reproducible.
"""
import argparse
import glob
import sys

import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402


def rgb_of_lab(c):
    from colour_fix import lab_to_rgb  # local import: keeps this file importable without scipy.ndimage cost

    return lab_to_rgb(np.array([c[0]]), np.array([c[1]]), np.array([c[2]]))[0]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("--k", type=int, default=9)
    a = ap.parse_args()
    pick = glob.glob(rf"D:\youtube_channel\characters\{a.who}\approved_pick\*.png")[0]
    im = np.asarray(Image.open(pick).convert("RGB"), dtype=np.float64) / 255.0
    lab = pc.lab(im).transpose(1, 2, 0)  # H, W, 3
    border = np.concatenate([lab[:20].reshape(-1, 3), lab[:, :20].reshape(-1, 3), lab[:, -20:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    d = np.linalg.norm(lab - bg, axis=2)
    fg = d > 14
    px = lab[fg]
    rng = np.random.default_rng(1)
    sub = px[rng.choice(len(px), size=min(150000, len(px)), replace=False)]
    cent, lbl = kmeans2(sub, a.k, minit="++", seed=1)
    share = np.bincount(lbl, minlength=a.k) / len(sub)
    print(f"{a.who}: foreground {fg.mean():.0%} of the frame; background Lab ~ {np.round(bg, 1).tolist()}")
    print(f"{'hex':8s} {'share':>6s}  Lab(L,a,b)           chroma  hue")
    for i in np.argsort(-share):
        c = cent[i]
        rgb = rgb_of_lab(c)
        print(f"{pc.hexof(np.clip(rgb, 0, 1)):8s} {share[i]:6.1%}  {c[0]:5.1f} {c[1]:6.1f} {c[2]:6.1f}   {np.hypot(c[1], c[2]):5.1f}  {np.degrees(np.arctan2(c[2], c[1])) % 360:5.0f}")
