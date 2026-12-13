"""Landscape source image for lying poses (JAY-16). The approved pick is never modified.
usage (ComfyUI venv python):  mk_land_ref.py <hollis|mosh>

Why: the edit model returns an image the same size as its source, so a lying pose generated from a portrait source comes
out small in a tall frame (pass 1). Here the standing reference is shrunk onto a wide canvas, and the pose job asks for the
whole body lying down to fill it.

Writes characters/<who>/refs/<who>_land_ref.png (1536x928, flat background, the reference at 90% of the canvas height,
centred) and records it, with its SHA-256, in refs/MANIFEST.json.
  Hollis: reference = refs/hollis_full_ref.png (the pick on a taller canvas, so legs and feet can be drawn)
  Mosh:   reference = the pick (full body already)
"""
import glob
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image

W, H = 1536, 928


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    who = sys.argv[1]
    D = rf"D:\youtube_channel\characters\{who}"
    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    full = rf"{D}\refs\{who}_full_ref.png"
    srcp = full if os.path.exists(full) else pick
    src = Image.open(srcp).convert("RGB")
    bg_src = np.asarray(Image.open(pick).convert("RGB"))
    bg = tuple(int(x) for x in np.median(bg_src[:60, :120].reshape(-1, 3), axis=0))
    h = int(H * 0.90)
    w = int(src.width * h / src.height)
    fig = src.resize((w, h), Image.LANCZOS)
    cv = Image.new("RGB", (W, H), bg)
    cv.paste(fig, ((W - w) // 2, (H - h) // 2))
    out = rf"{D}\refs\{who}_land_ref.png"
    cv.save(out)
    mp = rf"{D}\refs\MANIFEST.json"
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {"derived": {}}
    man.setdefault("derived", {})[os.path.basename(out)] = {"op": "shrink-onto-wide-canvas", "from": os.path.basename(srcp), "size": cv.size, "fill_rgb": list(bg), "sha256": sha(out)}
    json.dump(man, open(mp, "w", encoding="utf-8"), indent=1)
    print(out, cv.size, "fill", bg)


if __name__ == "__main__":
    main()
