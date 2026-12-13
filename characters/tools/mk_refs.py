"""Derive helper source images from the user-approved pick (JAY-16). The pick itself is never modified.
usage (ComfyUI venv python):  mk_refs.py <hollis|mosh>

Writes characters/<who>/refs/:
  <who>_head_ref.png   head-and-shoulders crop of the pick, resized to 1024x1024 (Lanczos). Used as the source for
                       expressions and the mouth chart, so framing and head size stay the same across all of them.
  <who>_full_ref.png   the pick on a taller canvas (flat background below) so the edit model has room to draw legs and
                       feet for the turnaround. Only created when the pick is cut off at the bottom (Hollis).
  MANIFEST.json        crop boxes, sizes, SHA-256 of the pick and of each derived file.
"""
import glob
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image

# crop box in pick pixels (left, top, right, bottom), chosen by eye on the 928x1152 picks
HEAD_BOX = {"hollis": (252, 15, 782, 545), "mosh": (225, 60, 775, 610)}
PAD_BOTTOM = {"hollis": 380, "mosh": 0}  # extra canvas rows


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    who = sys.argv[1]
    D = rf"D:\youtube_channel\characters\{who}"
    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    # --master (1 Dec 2026): derive the refs from <who>/master_nostripes/*.png (the pick with the stripes removed) instead of the pick
    src = glob.glob(rf"{D}\master_nostripes\*.png")[0] if "--master" in sys.argv[2:] else pick
    out = rf"{D}\refs"
    os.makedirs(out, exist_ok=True)
    im = Image.open(src).convert("RGB")
    man = {"pick": os.path.basename(pick), "pick_size": im.size, "pick_sha256": sha(pick), "source": os.path.basename(src), "source_sha256": sha(src), "derived": {}}

    box = HEAD_BOX[who]
    head = im.crop(box).resize((1024, 1024), Image.LANCZOS)
    p = rf"{out}\{who}_head_ref.png"
    head.save(p)
    man["derived"][os.path.basename(p)] = {"op": "crop+resize", "box": box, "size": head.size, "sha256": sha(p)}

    pad = PAD_BOTTOM[who]
    if pad:
        a = np.asarray(im)
        bg = np.median(a[:60, :120].reshape(-1, 3), axis=0).astype(np.uint8)  # top-left background patch
        canvas = Image.new("RGB", (im.width, im.height + pad), tuple(int(x) for x in bg))
        canvas.paste(im, (0, 0))
        p = rf"{out}\{who}_full_ref.png"
        canvas.save(p)
        man["derived"][os.path.basename(p)] = {"op": "pad-bottom", "pad_px": pad, "fill_rgb": [int(x) for x in bg], "size": canvas.size, "sha256": sha(p)}

    json.dump(man, open(rf"{out}\MANIFEST.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
