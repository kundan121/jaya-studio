"""Review contact sheets for a lead's model-sheet views (JAY-16).  Run: comfy python -I mk_review.py <hollis|mosh> [--cols N] [--only substr]

Writes JPEGs into characters/<who>/review/ (small, for eyeballing and for attaching to the task):
  all_base.jpg          every first-pass view, labelled with the garment dE vs the approved pick
  rerolls_<group>.jpg   one row per re-rolled view: [first pass | rr1 | rr2 | rr3] with dE under each
Nothing in sheets/ is touched.
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

FN = re.compile(r"^(?P<who>[a-z]+)_(?P<tag>.+)_s(?P<seed>\d+)\.png$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("--cell", type=int, default=300)
    ap.add_argument("--cols", type=int, default=6)
    a = ap.parse_args()
    D = rf"D:\youtube_channel\characters\{a.who}"
    out = rf"{D}\review"
    os.makedirs(out, exist_ok=True)
    spec = pc.MASKS[a.who]
    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    ref, _ = pc.garment(pick, spec)
    ref_lab = pc.lab(ref)

    def dE(path):
        c, _ = pc.garment(path, spec)
        return None if c is None else float(((pc.lab(c) - ref_lab) ** 2).sum() ** 0.5)

    files = {}
    for f in sorted(glob.glob(rf"{D}\sheets\{a.who}_*.png")):
        m = FN.match(os.path.basename(f))
        if m:
            files[m.group("tag")] = f
    base = {k: v for k, v in files.items() if "__rr" not in k and not k.startswith("test")}
    C = a.cell
    LAB = 34

    def cell(path, label):
        im = Image.open(path).convert("RGB")
        im.thumbnail((C, C))
        c = Image.new("RGB", (C, C + LAB), "white")
        c.paste(im, ((C - im.width) // 2, 0))
        ImageDraw.Draw(c).text((4, C + 4), label, fill="black")
        return c

    # all first-pass views
    keys = list(base)
    rows = (len(keys) + a.cols - 1) // a.cols
    sh = Image.new("RGB", (C * a.cols, (C + LAB) * rows), "white")
    for i, k in enumerate(keys):
        d = dE(base[k])
        lab = f"{k}  dE={'-' if d is None else round(d, 1)}"
        sh.paste(cell(base[k], lab), ((i % a.cols) * C, (i // a.cols) * (C + LAB)))
    sh.save(rf"{out}\all_base.jpg", quality=82)

    # re-roll rows
    rr = {}
    for k, v in files.items():
        if "__rr" in k:
            b, n = k.split("__rr")
            rr.setdefault(b, {})[int(n)] = v
    groups = {"expr": [], "mouth": [], "pose": [], "turn": [], "other": []}
    for b in sorted(rr):
        g = b.split("_")[0]
        groups.get(g, groups["other"]).append(b)
    for g, bs in groups.items():
        if not bs:
            continue
        sh = Image.new("RGB", (C * 4, (C + LAB) * len(bs)), "white")
        for r, b in enumerate(bs):
            items = [("first", base[b])] + [(f"rr{n}", rr[b][n]) for n in sorted(rr[b])]
            for i, (nm, p) in enumerate(items[:4]):
                d = dE(p)
                sh.paste(cell(p, f"{b} {nm} dE={'-' if d is None else round(d, 1)}"), (i * C, r * (C + LAB)))
        sh.save(rf"{out}\rerolls_{g}.jpg", quality=82)
        print(f"wrote rerolls_{g}.jpg ({len(bs)} rows)")
    print("wrote all_base.jpg")


if __name__ == "__main__":
    main()
