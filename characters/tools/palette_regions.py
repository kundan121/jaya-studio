r"""Measure each locked palette colour of a lead from the user-approved pick, by explicit region + Lab-range masks.
    D:\studio_media\envs\comfy\python.exe -I palette_regions.py <hollis|mosh> [--overlay out.jpg]

Each entry = a box (left, top, right, bottom in pick pixels) plus Lab ranges (L, chroma, hue degrees). The reported
colour is the median RGB of the pixels inside the box that satisfy the ranges, so it is reproducible and does not depend
on anyone's eye. 'key' = lightest-third median of the matching pixels (the key-light tone); 'median' = plain median.
The boxes/ranges were chosen by eye on the 928x1152 picks; the overlay shows which pixels each entry used.
"""
import argparse
import glob
import json
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402

# name: (box, (Lmin, Lmax), (Cmin, Cmax), (hmin, hmax) or None)
REGIONS = {
    "hollis": {
        "fur": ((330, 100, 640, 340), (60, 80), (14, 32), (55, 90)),
        "markings (stripes, tail rings, ears)": ((60, 300, 640, 1100), (18, 40), (5, 20), (35, 100)),
        "cardigan": ((250, 340, 720, 1060), (15, 60), (10, 40), (125, 165)),
        "shirt": ((440, 380, 640, 700), (82, 100), (2.5, 12), None),
        "trousers": ((330, 900, 640, 1152), (0, 20), (0, 12), None),
        "eyes (iris)": ((420, 140, 620, 230), (60, 90), (40, 90), (95, 125)),
        "ear inner / nose pink": ((330, 40, 640, 260), (55, 78), (16, 40), (20, 55)),
    },
    "mosh": {
        "hoodie": ((190, 280, 830, 860), (55, 90), (35, 80), (60, 95)),
        "fur (body, legs)": ((300, 800, 740, 1000), (38, 66), (4, 18), (30, 90)),
        "dark (mask, nose, paws, tail rings)": ((50, 140, 700, 1100), (0, 26), (0, 14), None),
        "cream (mask markings, muzzle, ear rims)": ((360, 90, 720, 330), (72, 100), (6, 30), (55, 100)),  # chroma >= 6 keeps the neutral grey background out
        "tail light bands": ((50, 560, 340, 920), (45, 66), (4, 18), (30, 90)),
        "eyes": ((470, 170, 620, 240), (0, 30), (4, 20), (20, 70)),
    },
}


def measure(who):
    pick = glob.glob(rf"D:\youtube_channel\characters\{who}\approved_pick\*.png")[0]
    im = np.asarray(Image.open(pick).convert("RGB"), dtype=np.float64) / 255.0
    lab = pc.lab(im).transpose(1, 2, 0)
    C = np.hypot(lab[..., 1], lab[..., 2])
    H = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    out, masks = {}, {}
    for name, (box, Lr, Cr, Hr) in REGIONS[who].items():
        m = np.zeros(C.shape, bool)
        l, t, r, b = box
        sub = (lab[t:b, l:r, 0] >= Lr[0]) & (lab[t:b, l:r, 0] <= Lr[1]) & (C[t:b, l:r] >= Cr[0]) & (C[t:b, l:r] <= Cr[1])
        if Hr:
            sub &= (H[t:b, l:r] >= Hr[0]) & (H[t:b, l:r] <= Hr[1])
        m[t:b, l:r] = sub
        n = int(m.sum())
        if n < 200:
            out[name] = dict(n=n, note="too few pixels")
            continue
        px = im[m]
        L = lab[m][:, 0]
        c = C[m]
        key = np.median(px[L >= np.quantile(L, 2 / 3)], axis=0)
        pure = np.median(px[c >= np.quantile(c, 2 / 3)], axis=0)  # chroma-peak tone: for tiny features whose edge pixels blend with neighbours
        out[name] = dict(n=n, median=pc.hexof(np.median(px, axis=0)), key=pc.hexof(key), pure=pc.hexof(pure))
        masks[name] = m
    return im, out, masks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=REGIONS)
    ap.add_argument("--overlay", default=None)
    a = ap.parse_args()
    im, out, masks = measure(a.who)
    print(json.dumps(out, indent=1))
    if a.overlay:
        pal = [(255, 0, 0), (0, 160, 255), (255, 0, 255), (0, 200, 0), (255, 160, 0), (140, 0, 255), (0, 220, 220)]
        ov = (im * 255).astype(np.uint8).copy()
        for i, (name, m) in enumerate(masks.items()):
            ov[m] = pal[i % len(pal)]
        Image.fromarray(ov).resize((464, 576)).save(a.overlay, quality=88)
        print("overlay:", a.overlay, list(masks))
