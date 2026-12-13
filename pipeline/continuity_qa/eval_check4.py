r"""Check-4 accuracy test (JAY-9): vision-model landmarks vs the hand-read landmarks in characters\<lead>\proportions.json,
then check 4 on every whole-character chosen view (each should PASS or be skipped as NOT_VISIBLE).

Run: D:\studio_media\envs\comfy\python.exe -I eval_check4.py
Output: D:\studio_media\logs\continuity_qa\check4_eval_<time>.json
"""
import json
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vlm  # noqa: E402
from eval_vlm import CH, WHO, views  # noqa: E402

MAP = {"ear_tip_y": ("y", "ear_tip"), "chin_y": ("y", "chin"), "sole_y": ("y", "sole"), "head_left_x": ("x", "head_left"),
       "head_right_x": ("x", "head_right"), "shoulder_left_x": ("x", "shoulder_left"), "shoulder_right_x": ("x", "shoulder_right"),
       "body_left_x": ("x", "body_left"), "body_right_x": ("x", "body_right")}

rep = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "accuracy": {}, "views": []}
for lead in WHO:
    prof = json.load(open(os.path.join(HERE, "profiles", f"{lead}.json"), encoding="utf-8"))
    pj = json.load(open(os.path.join(CH, lead, "proportions.json"), encoding="utf-8"))
    img = Image.open(os.path.join(CH, lead, "sheets", pj["image"])).convert("RGB")
    p, meta = vlm.landmarks(img, WHO[lead])
    w, h = img.size
    err = {}
    for k, (ax, key) in MAP.items():
        truth = pj["input"][ax].get(key)
        if truth is not None:
            got = p[k] * (w if ax == "x" else h) / 1000
            err[k] = {"truth_px": truth, "vlm_px": round(got), "err_pct_of_side": round(100 * (got - truth) / (w if ax == "x" else h), 2)}
    r = vlm.ratios(p, img.size)
    rep["accuracy"][lead] = {"image": pj["image"], "landmarks": err, "framing": {k: p[k] for k in ("full_body", "upright", "near_front")},
                             "ratios_vlm": r, "ratios_truth": {k: pj["metrics"][k] for k in prof["check4_proportions"]["targets"]},
                             "eval_s": meta["eval_s"]}
    print(lead, json.dumps(rep["accuracy"][lead], indent=1), flush=True)
    for k, f in views(os.path.join(CH, lead, "sheets")):
        c = vlm.check4(Image.open(f).convert("RGB"), WHO[lead], prof)
        rep["views"].append({"lead": lead, "view": k, "result": c["result"], "deviation": c.get("deviation"),
                             "framing": {x: (c.get("landmarks") or c.get("framing") or {}).get(x) for x in ("full_body", "upright", "near_front")}})
        print(lead, k, c["result"], c.get("deviation"), flush=True)
out = rf"D:\studio_media\logs\continuity_qa\check4_eval_{time.strftime('%Y%m%d_%H%M%S')}.json"
json.dump(rep, open(out, "w", encoding="utf-8"), indent=1)
print(out)
