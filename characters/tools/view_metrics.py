r"""Per-view proportion metrics for the candidate takes of a lead (JAY-16), to pick takes that line up across the turnaround.
    D:\studio_media\envs\comfy\python.exe -I view_metrics.py <hollis|mosh> [view ...]      (default: the four turn_ views)

For every candidate (ids as in mk_pick.py: p1 pass 1, a b c ... pass 2, n1 normalised) it prints
    H            figure height in px, ear tip to sole (figure bbox, ground shadow ignored)
    garment_top  first row of the garment (cardigan / hoodie) as a fraction of H from the ear tip   -> head + neck size
    garment_bot  last row of the garment, same scale                                                  -> torso length
    garment_w    widest garment row width / H                                                         -> body bulk
Views of one lead should agree on garment_top and garment_bot (within ~0.02) apart from real perspective changes;
the front view is the reference. Informational only: the choice is made by eye.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import colour_fix as cf  # noqa: E402
import mk_pick as mp  # noqa: E402
import mk_sheets as ms  # noqa: E402
import palette_check as pc  # noqa: E402


def metrics(who, path):
    im = Image.open(path).convert("RGB")
    l, t, r, b = ms.fig_bbox(im)
    H = b - t
    a = np.asarray(im, dtype=np.float64) / 255.0
    ref = cf.ref_stats(who)
    _, hard = cf.mask_of(a, cf.LOOSE[who], ref["chroma"])
    rows = hard.sum(1)
    ys = np.flatnonzero(rows >= 25)
    if not len(ys):
        return None
    return dict(H=H, top=(ys[0] - t) / H, bot=(ys[-1] - t) / H, w=int(rows.max()) / H)


def main():
    who = sys.argv[1]
    views = sys.argv[2:] or [k for k, _ in ms.TURN]
    print(f"{'view':12s} {'id':3s} {'H':>5s} {'garment_top':>12s} {'garment_bot':>12s} {'garment_w':>10s}  file")
    for v in views:
        for cid, p in mp.candidates(who, v, False).items():
            m = metrics(who, p)
            if m:
                print(f"{v:12s} {cid:3s} {m['H']:5d} {m['top']:12.3f} {m['bot']:12.3f} {m['w']:10.3f}  {os.path.basename(p)}")


if __name__ == "__main__":
    main()
