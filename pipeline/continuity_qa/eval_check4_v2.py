r"""Evaluate check 4 v2 (prop4.py) before it may gate (JAY-9).

Run: D:\studio_media\envs\comfy\python.exe -I eval_check4_v2.py
A accuracy   the two hand-measured front views (proportions.json): landmark error and ratio deviation, on the full
             image and on the auto-cropped image (what run_qa.py sends).
B should-pass every whole-character chosen view of both leads: pose-gate decision and result. A FAIL is a false fail.
C must-fail  each front view with (1) the head enlarged 25 % about the chin, (2) the image squeezed to 80 % width.
Output: D:\studio_media\logs\continuity_qa\check4v2_eval_<time>.json
"""
import json
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prop4  # noqa: E402
import qa_lib as q  # noqa: E402
from eval_vlm import CH, WHO, views  # noqa: E402

KEYS = {"ear_tip_y": ("y", "ear_tip"), "chin_y": ("y", "chin"), "sole_y": ("y", "sole"), "head_left_x": ("x", "head_left"),
        "head_right_x": ("x", "head_right"), "shoulder_left_x": ("x", "shoulder_left"), "shoulder_right_x": ("x", "shoulder_right"),
        "body_left_x": ("x", "body_left"), "body_right_x": ("x", "body_right")}


def big_head(img, pj, f=1.25):
    y, x = pj["input"]["y"], pj["input"]["x"]
    pad = 0.15 * (x["head_right"] - x["head_left"])
    box = (int(x["head_left"] - pad), int(y["ear_tip"] - 10), int(x["head_right"] + pad), int(y["chin"]))
    head = img.crop(box)
    hw, hh = round(head.width * f), round(head.height * f)
    out = img.copy()
    cx = (box[0] + box[2]) // 2
    # soft oval mask, so the paste leaves no rectangular seam across the hood or collar (JAY-61 retest)
    from PIL import ImageDraw, ImageFilter
    m = Image.new("L", (hw, hh), 0)
    ImageDraw.Draw(m).ellipse((0, 0, hw - 1, hh - 1), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(2, hw // 40)))
    out.paste(head.resize((hw, hh)), (cx - hw // 2, box[3] - hh), m)
    return out


def big_head_tall(img, pj, f=1.25):
    """Art Director, JAY-61: enlarge the head but extend the canvas upward so the whole body stays in frame."""
    y = pj["input"]["y"]
    extra = int((f - 1) * (y["chin"] - y["ear_tip"])) + 40
    canvas = Image.new("RGB", (img.width, img.height + extra), img.getpixel((2, 2)))
    canvas.paste(img, (0, extra))
    pj2 = json.loads(json.dumps(pj))
    for k in pj2["input"]["y"]:
        pj2["input"]["y"][k] += extra
    return big_head(canvas, pj2, f)


def squeeze(img, f=0.8):
    s = img.resize((round(img.width * f), img.height))
    out = Image.new("RGB", img.size, img.getpixel((2, 2)))
    out.paste(s, ((img.width - s.width) // 2, 0))
    return out


def run(img, lead, prof):
    c = prop4.check4(img, WHO[lead], prof)
    return {"result": c["result"], "deviation": c.get("deviation"), "ratios": c.get("ratios"), "pose_gate": c.get("pose_gate"),
            "framing": {k: c["framing"].get(k) for k in ("full_body", "upright", "near_front")}, "landmarks_px": c.get("landmarks_px"),
            "note": c.get("note"), "skipped_because": c.get("skipped_because"), "advisory": c.get("advisory")}


def main():
    rep = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "version": "check4 v2", "A": {}, "B": [], "C": []}
    for lead in WHO:
        prof = json.load(open(os.path.join(HERE, "profiles", f"{lead}.json"), encoding="utf-8"))
        pj = json.load(open(os.path.join(CH, lead, "proportions.json"), encoding="utf-8"))
        img = Image.open(os.path.join(CH, lead, "sheets", pj["image"])).convert("RGB")
        r = run(img, lead, prof)
        err = None
        if r["landmarks_px"]:
            err = {k: round(100 * (r["landmarks_px"][k] - pj["input"][ax][key]) / (img.width if ax == "x" else img.height), 2)
                   for k, (ax, key) in KEYS.items()}
        truth_dev = {k: round(pj["metrics"][k] / t - 1, 4) for k, t in prof["check4_proportions"]["targets"].items()}
        rep["A"][lead] = {"full": dict(r, landmark_err_pct=err), "autocrop": run(q.autocrop(img), lead, prof), "truth_vs_target": truth_dev}
        print("A", lead, "full", r["result"], r["deviation"], "err%", err, flush=True)
        print("A", lead, "crop", rep["A"][lead]["autocrop"]["result"], rep["A"][lead]["autocrop"]["deviation"], flush=True)
        # D crop drift (Art Director, JAY-61): heads tall on the same front view at several crop margins
        drift = {}
        for name, im in (("full", img), ("pad8", q.autocrop(img, 8)), ("pad60", q.autocrop(img, 60)), ("pad150", q.autocrop(img, 150))):
            d = run(im, lead, prof)
            drift[name] = {"result": d["result"], "deviation": d["deviation"], "skipped_because": d.get("skipped_because")}
        ht = [v["deviation"]["heads_tall"] for v in drift.values() if v["deviation"]]
        rep.setdefault("D", {})[lead] = {"crops": drift, "heads_tall_spread": round(max(ht) - min(ht), 4) if ht else None}
        print("D", lead, "heads_tall by crop", {k: (v["deviation"] or {}).get("heads_tall") for k, v in drift.items()},
              "spread", rep["D"][lead]["heads_tall_spread"], flush=True)
        if "--only-a" in sys.argv:
            continue
        cases = [("big_head", big_head(img, pj)), ("big_head_tall", big_head_tall(img, pj)), ("squeeze80", squeeze(img))]
        if "--only-c" in sys.argv:
            cases = [c for c in cases if c[0] == "big_head_tall"]
        for name, im in cases:
            c = run(q.autocrop(im), lead, prof)
            rep["C"].append(dict(c, lead=lead, case=name))
            print("C", lead, name, c["result"], c["deviation"], c.get("skipped_because") or "", flush=True)
        if "--only-c" in sys.argv:
            continue
        for k, f in views(os.path.join(CH, lead, "sheets")):
            c = run(q.autocrop(Image.open(f).convert("RGB")), lead, prof)
            rep["B"].append(dict(c, lead=lead, view=k))
            print("B", lead, k, c["result"], c["deviation"], {g: v for g, v in (c["pose_gate"] or {}).items() if not v}, flush=True)
    b = rep["B"]
    rep["summary"] = {"B_pass": [x["lead"] + ":" + x["view"] for x in b if x["result"] == "PASS"],
                      "B_false_fail": [x["lead"] + ":" + x["view"] for x in b if x["result"] == "FAIL"],
                      "B_skipped": sum(x["result"] in ("SKIPPED", "NOT_VISIBLE") for x in b),
                      "D_heads_tall_spread": {l: v["heads_tall_spread"] for l, v in rep.get("D", {}).items()},
                      "C_caught": [x["lead"] + ":" + x["case"] for x in rep["C"] if x["result"] == "FAIL"],
                      "C_missed": [x["lead"] + ":" + x["case"] + ":" + x["result"] for x in rep["C"] if x["result"] != "FAIL"]}
    out = rf"D:\studio_media\logs\continuity_qa\check4v2_eval_{time.strftime('%Y%m%d_%H%M%S')}.json"
    json.dump(rep, open(out, "w", encoding="utf-8"), indent=1)
    print("SUMMARY", json.dumps(rep["summary"]))
    print(out)


if __name__ == "__main__":
    main()
