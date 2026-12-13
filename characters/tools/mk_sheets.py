r"""Compose the model-sheet images for one lead from the chosen takes (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I mk_sheets.py <hollis|mosh> [--selected sheets/selected.json] [--out DIR] [--draft]

Reads characters/<who>/sheets/selected.json  (view key -> file name inside sheets/, or an absolute path) and
characters/<who>/palette.json (locked palette + proportions landmarks), and writes JPEGs to characters/<who>/model_sheet/:
    <who>_1_turnaround.jpg      4 views on a common ground line and figure height, proportion guide lines, palette strip
    <who>_2_expressions.jpg     16 expressions, head and shoulders
    <who>_3_poses.jpg           12 action poses
    <who>_4_hands_mouths.jpg    hands + 8 mouth shapes
    <who>_5_dos_donts.jpg       on-model examples vs. rejected takes (only if selected.json has a '_donts' list)
--draft stamps every sheet 'DRAFT - not frozen'. Nothing is frozen until the user approves the Character Bible.
selected.json keys: turn_front turn_34 turn_side turn_back, expr_00_happy .. expr_15_laughing, pose_00_running ..
pose_11_celebrating, hands, mouth_closed mouth_A-open mouth_E-wide mouth_O-round mouth_M-pressed mouth_F-teeth
mouth_L-tongue mouth_rest-smile, optional _donts: [[file, caption], ...]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402

W = 2400
BG = (244, 242, 238)
INK = (32, 32, 32)
MUTE = (112, 112, 112)
RULE = (205, 200, 192)

EXPR = ["expr_%02d_%s" % (i, n) for i, n in enumerate(["happy", "sad", "angry", "surprised", "scared", "smug", "embarrassed", "bored", "sleepy", "excited", "confused", "disgusted", "determined", "smirking", "crying", "laughing"])]
POSE = ["pose_%02d_%s" % (i, n) for i, n in enumerate(["running", "jumping", "falling", "slipping", "sneaking", "pointing", "shrugging", "facepalming", "carrying", "sitting", "lying", "celebrating"])]
MOUTH = ["mouth_" + m for m in ["closed", "A-open", "E-wide", "O-round", "M-pressed", "F-teeth", "L-tongue", "rest-smile"]]
TURN = [("turn_front", "FRONT"), ("turn_34", "THREE-QUARTER"), ("turn_side", "SIDE"), ("turn_back", "BACK")]


def font(sz, bold=False):
    names = (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"])
    for n in names:
        p = os.path.join(r"C:\Windows\Fonts", n)
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def load(D, name):
    p = name if os.path.isabs(name) else os.path.join(D, "sheets", name)
    return Image.open(p).convert("RGB")


def fig_bbox(im, thr=18):
    """Bounding box of the figure: pixels at least `thr` Lab units from the border colour. A soft ground shadow stays below the threshold."""
    a = np.asarray(im, dtype=np.float64) / 255.0
    lab = pc.lab(a).transpose(1, 2, 0)
    border = np.concatenate([lab[:15].reshape(-1, 3), lab[:, :15].reshape(-1, 3), lab[:, -15:].reshape(-1, 3)])
    d = np.linalg.norm(lab - np.median(border, axis=0), axis=2)
    m = d > thr
    ys, xs = np.flatnonzero(m.sum(1) >= 3), np.flatnonzero(m.sum(0) >= 3)
    return int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1


def header(cv, title, sub, who, draft):
    d = ImageDraw.Draw(cv)
    d.text((48, 34), title, font=font(58, True), fill=INK)
    d.text((50, 108), sub, font=font(26), fill=MUTE)
    if draft:
        t = "DRAFT - NOT FROZEN"
        f = font(26, True)
        w = d.textlength(t, font=f)
        d.rounded_rectangle((W - 48 - w - 30, 40, W - 48, 88), 10, outline=(178, 60, 40), width=3)
        d.text((W - 48 - w - 15, 49), t, font=f, fill=(178, 60, 40))
    d.line((48, 150, W - 48, 150), fill=RULE, width=2)


def tile(im, size, label=None, pad=6):
    """Fit `im` inside a square-ish `size` (w,h) box on white, label underneath."""
    w, h = size
    t = Image.new("RGB", (w, h + (34 if label else 0)), (255, 255, 255))
    c = im.copy()
    c.thumbnail((w - 2 * pad, h - 2 * pad), Image.LANCZOS)
    t.paste(c, ((w - c.width) // 2, (h - c.height) // 2))
    if label:
        ImageDraw.Draw(t).text((10, h + 4), label, font=font(21), fill=INK)
    return t


def wrap(d, text, f, maxw, maxlines=3):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines[:maxlines]


def swatch_strip(cv, y, pal, h=120):
    d = ImageDraw.Draw(cv)
    items = []
    for c in pal["colours"]:
        items.append((c["name"], c["hex"], c.get("role", "")))
        if c.get("shade"):
            items.append((c["name"] + " (shade)", c["shade"], "derived by lighting"))
    for c in pal.get("accents", []):
        items.append((c["name"] + " (accent)", c["hex"], c.get("role", "")))
    n = len(items)
    gap = 18
    cw = (W - 96 - gap * (n - 1)) // n
    small = font(17)
    for i, (name, hx, role) in enumerate(items):
        x = 48 + i * (cw + gap)
        d.rounded_rectangle((x, y, x + cw, y + h), 12, fill=hx, outline=RULE, width=2)
        d.text((x, y + h + 8), hx, font=font(26, True), fill=INK)
        d.text((x, y + h + 40), name, font=font(21), fill=INK)
        for j, ln in enumerate(wrap(d, role, small, cw)):
            d.text((x, y + h + 68 + j * 21), ln, font=small, fill=MUTE)
    return y + h + 140


def sheet_turnaround(who, D, sel, pal, draft):
    """Equal-size tiles. Every figure is scaled so that ear tip to sole = FH, its sole stands on ONE ground line and its
    ear tip sits on ONE top line (placed by the figure bounding box, not by a crop), so the proportion guide lines,
    drawn at fractions of FH, are exact for all four views."""
    ims = {k: load(D, sel[k]) for k, _ in TURN}
    boxes = {k: fig_bbox(im) for k, im in ims.items()}
    m = 28  # margin above and below the figure inside its tile
    gap = 24
    cellw = (W - 96 - 3 * gap) // 4
    # figure height that makes the widest view fit its quarter of the page
    FH = int(min(1000, min((cellw - 2 * m) * (b - t) / max(r - l, 1) for (l, t, r, b) in boxes.values())))
    Ht = FH + 2 * m
    tiles = {}
    for k, im in ims.items():
        l, t, r, b = boxes[k]
        s = FH / (b - t)
        a = np.asarray(im, dtype=np.float64)
        border = np.concatenate([a[:15].reshape(-1, 3), a[:, :15].reshape(-1, 3), a[:, -15:].reshape(-1, 3)])
        fill = tuple(int(x) for x in np.median(border, axis=0))
        big = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        tl = Image.new("RGB", (cellw, Ht), fill)
        tl.paste(big, (int(cellw / 2 - (l + r) / 2 * s), int(Ht - m - b * s)))  # bbox centre -> tile centre, bbox bottom -> ground line
        tiles[k] = tl
    H = 150 + 40 + Ht + 60 + 330
    cv = Image.new("RGB", (W, H), BG)
    header(cv, f"{who.upper()} - model sheet 1 of 5: turnaround", f"{pal['title']}  |  {pal['one_liner']}", who, draft)
    d = ImageDraw.Draw(cv)
    top = 190
    for i, (k, lab) in enumerate(TURN):
        x = 48 + i * (cellw + gap)
        cv.paste(tiles[k], (x, top))
        d.text((x + 4, top + Ht + 12), lab, font=font(26, True), fill=INK)
    ground = top + Ht
    fig_top = top + m  # y of the ear tip in every tile
    # proportion guides: fraction of figure height measured from the ear tip (0.00) to the sole (1.00), read on the front view
    guides = [("ear tip", 0.0), *pal.get("landmarks", {}).items(), ("sole", 1.0)]
    fg = font(18)
    last_label = -999
    for name, frac in guides:
        y = int(fig_top + frac * FH)
        d.line((48, y, W - 48, y), fill=(214, 150, 132), width=1)
        txt = f"{name}  {frac:.2f}"
        tw = d.textlength(txt, font=fg)
        ly = max(y - 23, last_label + 24)  # keep labels of close lines (ear tip / skull top) from overlapping: push the lower one down
        last_label = ly
        d.rounded_rectangle((50, ly, 50 + tw + 12, ly + 22), 5, fill=BG)
        d.text((56, ly), txt, font=fg, fill=(178, 60, 40))
    swatch_strip(cv, ground + 70, pal)
    return cv


def sheet_grid(who, D, sel, keys, cols, cell, title, sub, pal, draft, labels=None, extra=None):
    tiles = [tile(load(D, sel[k]), cell, (labels or {}).get(k, k.split("_", 2)[-1] if k.startswith(("expr", "pose")) else k.replace("mouth_", "")), pad=4) for k in keys]
    rows = (len(tiles) + cols - 1) // cols
    th = tiles[0].height
    gap = 22
    cw = cell[0]
    left = (W - (cols * cw + (cols - 1) * gap)) // 2
    H = 150 + 40 + rows * (th + gap) + (extra.height + 30 if extra else 0) + 30
    cv = Image.new("RGB", (W, H), BG)
    header(cv, title, sub, who, draft)
    for i, t in enumerate(tiles):
        cv.paste(t, (left + (i % cols) * (cw + gap), 190 + (i // cols) * (th + gap)))
    if extra:
        cv.paste(extra, (left, 190 + rows * (th + gap) + 10))
    return cv


def sheet_dos_donts(who, D, sel, pal, draft):
    """Row 1 = on-model examples, row 2 = rejected takes with the reason. Lists come from selected.json (_dos / _donts)."""
    dos, donts = sel.get("_dos", []), sel.get("_donts", [])
    cols, cell, gap = 4, (540, 600), 22
    small, big = font(21), font(34, True)
    left = (W - (cols * cell[0] + (cols - 1) * gap)) // 2
    d0 = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    def row(items, y, cv, head, colour):
        ImageDraw.Draw(cv).text((left, y), head, font=big, fill=colour)
        y += 52
        for i, (ref, cap) in enumerate(items[:cols]):
            t = tile(load(D, sel.get(ref, ref)), cell, None, pad=4)
            x = left + i * (cell[0] + gap)
            cv.paste(t, (x, y))
            for j, ln in enumerate(wrap(d0, cap, small, cell[0] - 8, 3)):
                ImageDraw.Draw(cv).text((x + 4, y + cell[1] + 8 + j * 26), ln, font=small, fill=INK)
        return y + cell[1] + 8 + 3 * 26 + 24

    H = 150 + 20 + 2 * (52 + cell[1] + 8 + 3 * 26 + 24) + 20
    cv = Image.new("RGB", (W, H), BG)
    header(cv, f"{who.upper()} - model sheet 5 of 5: do and don't", f"{pal['title']}  |  {pal['one_liner']}", who, draft)
    y = row(dos, 175, cv, "DO: on-model", (40, 120, 60))
    row(donts, y, cv, "DON'T: rejected takes, and why", (178, 60, 40))
    return cv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("--selected", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    D = rf"D:\youtube_channel\characters\{a.who}"
    sel = json.load(open(a.selected or rf"{D}\sheets\selected.json", encoding="utf-8"))
    pal = json.load(open(rf"{D}\palette.json", encoding="utf-8"))
    out = a.out or rf"{D}\model_sheet"
    os.makedirs(out, exist_ok=True)
    sub = f"{pal['title']}  |  {pal['one_liner']}"
    n = 0

    def save(cv, name):
        nonlocal n
        p = rf"{out}\{a.who}_{name}.jpg"
        cv.save(p, quality=90)
        n += 1
        print("wrote", p, cv.size)

    if all(k in sel for k, _ in TURN):
        save(sheet_turnaround(a.who, D, sel, pal, a.draft), "1_turnaround")
    if all(k in sel for k in EXPR):
        save(sheet_grid(a.who, D, sel, EXPR, 4, (540, 540), f"{a.who.upper()} - model sheet 2 of 5: 16 expressions", sub, pal, a.draft), "2_expressions")
    if all(k in sel for k in POSE):
        save(sheet_grid(a.who, D, sel, POSE, 4, (540, 680), f"{a.who.upper()} - model sheet 3 of 5: 12 action poses", sub, pal, a.draft), "3_poses")
    if all(k in sel for k in MOUTH) and "hands" in sel:
        hands = tile(load(D, sel["hands"]), (1100, 560), "hands: open palm and fist", pad=4)
        sub4 = sub + "  |  mouth chart: reference for reactions only (Channel A has no dialogue)"
        save(sheet_grid(a.who, D, sel, MOUTH, 4, (540, 540), f"{a.who.upper()} - model sheet 4 of 5: hands and mouth shapes", sub4, pal, a.draft, extra=hands), "4_hands_mouths")
    if sel.get("_dos") and sel.get("_donts"):
        save(sheet_dos_donts(a.who, D, sel, pal, a.draft), "5_dos_donts")
    print("sheets written:", n)


if __name__ == "__main__":
    main()
