r"""Silhouette test for the two Channel A leads (JAY-16): each must read as a different solid black shape.
    D:\studio_media\envs\comfy\python.exe -I mk_silhouette.py [--views turn_front turn_34] [--out DIR]

Takes each lead's selected views from characters/<who>/sheets/selected.json, turns the figure into a solid black shape
(pixels far from the background colour, holes filled), and writes
    silhouette_test.jpg   both leads at the same height, large and thumbnail size (96 px), side by side
    silhouette_metrics.json   per view: width/height of the body box, fill ratio, and the overlap (IoU) between the two
                              leads' shapes after scaling to the same height and centring.
Clearly different width/height ratios and a visual check mean the two read differently even as black shapes (brief step 1).
IoU is informational only: two filled shapes of the same height always overlap in the middle, so it is not a pass/fail
threshold. The user approves the shapes together with each Character Bible.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402

ROOT = r"D:\youtube_channel\characters"


def silhouette(path, thr=14):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float64) / 255.0
    lab = pc.lab(a).transpose(1, 2, 0)
    border = np.concatenate([lab[:15].reshape(-1, 3), lab[:, :15].reshape(-1, 3), lab[:, -15:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    m = np.linalg.norm(lab - bg, axis=2) > thr
    # a cast shadow is darker than the background, neutral or cool, and sits low in the frame: drop it
    ys = np.flatnonzero(m.any(1))
    low = np.arange(m.shape[0])[:, None] > ys[0] + 0.78 * (ys[-1] - ys[0])
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    m &= ~((chroma < 9) & (lab[..., 2] < bg[2] + 1.5) & (lab[..., 0] < bg[0] - 3) & low)
    # a pale warm neck or a white shirt is only a few Lab units from a neutral grey background, so the lightness test above
    # misses it and leaves a hole in the chest. Warm-tinted pixels (clear chroma difference from the neutral background)
    # in the upper part of the figure belong to the figure: add them. The warm floor of some renders is in the low rows, so it is excluded.
    warm = ((np.abs(lab[..., 1] - bg[1]) > 3.2) | (np.abs(lab[..., 2] - bg[2]) > 3.2)) & ~low
    m |= ndimage.binary_opening(warm, iterations=2)
    m = ndimage.binary_opening(m, iterations=2)
    # a white or cream shirt is almost background-coloured, so it shows up as a hole between the cardigan edges:
    # bridge the open front with a large closing (on an edge-padded copy so the frame border does not erode) and fill holes
    P = 40
    mp = np.pad(m, P, mode="edge")
    mp = ndimage.binary_closing(mp, iterations=14)
    mp = ndimage.binary_fill_holes(mp)
    m = mp[P:-P, P:-P]
    lbl, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lbl, index=np.arange(1, n + 1))
        m = np.isin(lbl, 1 + np.flatnonzero(sizes >= 0.05 * sizes.max()))
    ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    m = m[ys[0] : ys[-1] + 1, xs[0] : xs[-1] + 1]
    return m


def fit(m, h):
    s = h / m.shape[0]
    img = Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, int(m.shape[1] * s)), h), Image.LANCZOS)
    return np.asarray(img) > 127


def iou(a, b):
    w = max(a.shape[1], b.shape[1])
    pad = lambda x: np.pad(x, ((0, 0), ((w - x.shape[1]) // 2, w - x.shape[1] - (w - x.shape[1]) // 2)))  # noqa: E731
    a, b = pad(a), pad(b)
    return float((a & b).sum() / max((a | b).sum(), 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", nargs="+", default=["turn_front", "turn_34"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--sel", default="selected.json", help="selection file name inside each lead's sheets/ folder")
    a = ap.parse_args()
    out = a.out or ROOT
    sel = {w: json.load(open(rf"{ROOT}\{w}\sheets\{a.sel}", encoding="utf-8")) for w in ("hollis", "mosh")}
    H = 700
    cols, metrics = [], {}
    for v in a.views:
        sh = {w: silhouette(rf"{ROOT}\{w}\sheets\{sel[w][v]}") for w in sel}
        fs = {w: fit(sh[w], H) for w in sh}
        metrics[v] = {
            "hollis_w_over_h": round(sh["hollis"].shape[1] / sh["hollis"].shape[0], 3),
            "mosh_w_over_h": round(sh["mosh"].shape[1] / sh["mosh"].shape[0], 3),
            "hollis_fill": round(float(sh["hollis"].mean()), 3),
            "mosh_fill": round(float(sh["mosh"].mean()), 3),
            "iou_same_height": round(iou(fs["hollis"], fs["mosh"]), 3),
        }
        cols.append((v, fs))
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 26)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 40)
    gap = 60
    width = sum(fs["hollis"].shape[1] + fs["mosh"].shape[1] + gap for _, fs in cols) + gap * 2 + 360
    cv = Image.new("RGB", (width, H + 260), (255, 255, 255))
    d = ImageDraw.Draw(cv)
    d.text((40, 20), "Silhouette test: Hollis (verticals, triangles) vs Mosh (circles)", font=fb, fill=(30, 30, 30))
    x = 40
    for v, fs in cols:
        for w in ("hollis", "mosh"):
            m = fs[w]
            cv.paste(Image.fromarray(((~m) * 255).astype(np.uint8)).convert("RGB"), (x, 110 + H - m.shape[0]))
            d.text((x, 118 + H), f"{w.upper()}  {v}", font=f, fill=(30, 30, 30))
            x += m.shape[1] + gap // 2
        x += gap
    # thumbnails (96 px tall) in the right-hand column
    tx = x + 20
    for i, w in enumerate(("hollis", "mosh")):
        m = fit(silhouette(rf"{ROOT}\{w}\sheets\{sel[w][a.views[0]]}"), 96)
        cv.paste(Image.fromarray(((~m) * 255).astype(np.uint8)).convert("RGB"), (tx + i * 140, 130))
    d.text((tx, 240), "96 px thumbnails", font=f, fill=(90, 90, 90))
    os.makedirs(out, exist_ok=True)
    cv.crop((0, 0, min(cv.width, tx + 320), H + 200)).save(rf"{out}\silhouette_test.jpg", quality=90)  # clamp: a crop wider than the canvas adds a black strip
    json.dump(metrics, open(rf"{out}\silhouette_metrics.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(metrics, indent=1))
