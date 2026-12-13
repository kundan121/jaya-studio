r"""Written proportions for a lead, from hand-read landmarks on the selected front view (JAY-16, plan 4.1 / 4.5).
    D:\studio_media\envs\comfy\python.exe -I measure_proportions.py <hollis|mosh> [--write]

Input  characters/<who>/landmarks_input.json  (pixel coordinates of the front-view image named inside it, read from
       tools/grid_view.py crops):
         {"image": "<file in sheets/ or abs path>", "y": {name: pixel_row, ...}, "x": {name: pixel_col, ...}}
       y names:  ear_tip  skull_top  eye_line  chin  shoulder  waist  hem  crotch  sole   (hem = bottom of cardigan / hoodie)
       x names:  head_left  head_right  eye_l_outer eye_l_inner eye_r_inner eye_r_outer  shoulder_left shoulder_right
                 body_left body_right (widest point of the cardigan / hoodie, sleeves and belly included)
       Names a lead does not have may simply be left out; metrics that need them are skipped.
Output prints a table. With --write it also
  * updates characters/<who>/palette.json["landmarks"]: y landmarks as a fraction of figure height measured from the ear
    tip (0.0) to the sole (1.0). mk_sheets.py draws these as guide lines across all four turnaround views;
  * writes characters/<who>/proportions.json (every metric, the input, and the SHA-256 of the image);
  * writes characters/<who>/review/proportions_overlay.jpg: the landmarks drawn on the image, to check the readings by eye.
Tolerance for Continuity QA is set in the Bible (default +-10 % on each ratio).
"""
import argparse
import hashlib
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\youtube_channel\characters"


def metrics(y, x):
    """-> ordered list of (key, value, how it is defined). Skips anything whose landmarks are missing."""
    out = []

    def add(key, how, fn):
        try:
            out.append((key, float(fn()), how))
        except KeyError:
            pass

    H = lambda: y["sole"] - y["ear_tip"]  # noqa: E731
    head = lambda: y["chin"] - y["ear_tip"]  # noqa: E731
    skull = lambda: y["chin"] - y["skull_top"]  # noqa: E731
    hw = lambda: x["head_right"] - x["head_left"]  # noqa: E731
    add("figure_height_px", "ear tip to sole, pixels of the measured image", H)
    add("heads_tall", "figure height / head height (ear tip to chin)", lambda: H() / head())
    add("head_height_over_figure", "head height (ear tip to chin) / figure height", lambda: head() / H())
    add("head_width_over_skull_height", "head width (cheek tuft to cheek tuft) / skull height (top of skull to chin)", lambda: hw() / skull())
    add("ear_height_over_head", "ear height above the skull / head height (ear tip to chin)", lambda: (y["skull_top"] - y["ear_tip"]) / head())
    add("eye_line_from_chin_over_skull", "eye line height above the chin / skull height", lambda: (y["chin"] - y["eye_line"]) / skull())
    add("eye_gap_over_eye_width", "gap between the inner eye corners / mean eye width", lambda: (x["eye_r_inner"] - x["eye_l_inner"]) / (((x["eye_l_inner"] - x["eye_l_outer"]) + (x["eye_r_outer"] - x["eye_r_inner"])) / 2))
    add("shoulder_width_over_head_width", "shoulder width (garment, at the shoulder line) / head width", lambda: (x["shoulder_right"] - x["shoulder_left"]) / hw())
    add("body_width_over_head_width", "widest garment width (sleeves / belly included) / head width", lambda: (x["body_right"] - x["body_left"]) / hw())
    add("body_width_over_figure", "widest garment width / figure height", lambda: (x["body_right"] - x["body_left"]) / H())
    add("shoulder_line_from_top", "shoulder line, fraction of figure height from the ear tip", lambda: (y["shoulder"] - y["ear_tip"]) / H())
    add("waist_from_top", "waistband / belt line, fraction of figure height from the ear tip", lambda: (y["waist"] - y["ear_tip"]) / H())
    add("hem_from_top", "garment hem, fraction of figure height from the ear tip", lambda: (y["hem"] - y["ear_tip"]) / H())
    add("crotch_from_top", "crotch / leg split, fraction of figure height from the ear tip", lambda: (y["crotch"] - y["ear_tip"]) / H())
    add("leg_length_over_figure", "crotch (or hem, if the crotch is hidden) to sole / figure height", lambda: (y["sole"] - y.get("crotch", y["hem"])) / H())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=["hollis", "mosh"])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    D = rf"{ROOT}\{a.who}"
    inp = json.load(open(rf"{D}\landmarks_input.json", encoding="utf-8"))
    img = inp["image"] if os.path.isabs(inp["image"]) else rf"{D}\sheets\{inp['image']}"
    y, x = inp["y"], inp["x"]
    ms = metrics(y, x)
    print(f"{a.who}: {os.path.basename(img)}")
    for k, v, how in ms:
        print(f"  {k:34s} {v:9.3f}   {how}")
    if not a.write:
        return
    H = y["sole"] - y["ear_tip"]
    label = {"crotch": "leg split"}  # the visible split between the legs, which is what can be seen under a long cardigan
    marks = {label.get(n, n.replace("_", " ")): round((v - y["ear_tip"]) / H, 4) for n, v in y.items() if n not in ("sole", "ear_tip")}
    pp = rf"{D}\palette.json"
    pal = json.load(open(pp, encoding="utf-8"))
    pal["landmarks"] = dict(sorted(marks.items(), key=lambda kv: kv[1]))
    json.dump(pal, open(pp, "w", encoding="utf-8"), indent=1)
    sha = hashlib.sha256(open(img, "rb").read()).hexdigest()
    prop = {"who": a.who, "image": os.path.basename(img), "image_sha256": sha, "input": inp, "metrics": {k: round(v, 4) for k, v, _ in ms}, "definitions": {k: how for k, _, how in ms}, "qa_tolerance_default": 0.10}
    json.dump(prop, open(rf"{D}\proportions.json", "w", encoding="utf-8"), indent=1)
    im = Image.open(img).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 22)
    for n, v in y.items():
        d.line((0, v, im.width, v), fill=(255, 40, 0, 190), width=2)
        d.text((8, v - 26), n, font=f, fill=(200, 30, 0, 255))
    for n, v in x.items():
        d.line((v, 0, v, im.height), fill=(0, 90, 255, 170), width=2)
        d.text((v + 4, im.height - 30 - (sum(map(ord, n)) % 6) * 24), n, font=f, fill=(0, 60, 200, 255))
    os.makedirs(rf"{D}\review", exist_ok=True)
    op = rf"{D}\review\proportions_overlay.jpg"
    im.save(op, quality=88)
    print("wrote palette.json landmarks, proportions.json,", op)


if __name__ == "__main__":
    main()
