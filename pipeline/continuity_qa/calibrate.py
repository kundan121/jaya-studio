r"""Propose starting thresholds for Continuity QA from the Character Bible sheets (JAY-9).

Run: D:\studio_media\envs\comfy\python.exe -I calibrate.py [--device cuda:0]
Positives: the whole-character chosen views in sheets\selected.json of a lead (turnaround, expressions, poses;
not the hands insert or the mouth chart), scored against that lead's references (turnaround + 16 expressions).
A reference is scored leave-one-out, so it never matches itself.
Negatives: the same views scored against the OTHER lead's references.
Proposed identity threshold per model = 5th percentile of the positives, reported with the margin over the
highest negative. Nothing is written into the profiles: the Art Director and the owner approve the numbers first.
Also runs checks 1 and 2 on every chosen view (they should pass on the Bible's own sheets).
Output: D:\studio_media\logs\continuity_qa\calibration_<date>.json
"""
import argparse
import json
import os
import time

import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I does not add the script folder
import qa_lib as q  # noqa: E402
LOGDIR = r"D:\studio_media\logs\continuity_qa"


def chosen_views(lead):
    base = rf"D:\youtube_channel\characters\{lead}\sheets"
    sel = json.load(open(os.path.join(base, "selected.json"), encoding="utf-8"))
    return [(k, os.path.join(base, v)) for k, v in sel.items() if not k.startswith("_") and isinstance(v, str)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    profs = {l: json.load(open(os.path.join(HERE, "profiles", f"{l}.json"), encoding="utf-8")) for l in ("hollis", "mosh")}
    emb = q.Embedder(a.device)
    refs = {l: q.reference_embeddings(emb, p) for l, p in profs.items()}
    report = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "status": "PROPOSAL from unfrozen draft sheets",
              "leads": {}}
    for lead, prof in profs.items():
        other = "mosh" if lead == "hollis" else "hollis"
        ref_files = [os.path.normcase(r["file"]) for r in prof["check3_identity"]["references"]]
        rows = []
        for view, f in chosen_views(lead):
            img = Image.open(f).convert("RGB")
            crop = q.autocrop(img)
            e = {k: v[0] for k, v in emb.embed([crop]).items()}
            ex = ref_files.index(os.path.normcase(f)) if os.path.normcase(f) in ref_files else None
            pos = q.check3(e, refs[lead][1], prof, exclude=ex)["max_similarity"]
            neg = q.check3(e, refs[other][1], profs[other])["max_similarity"]
            c1 = q.check1(crop, prof)
            c2 = q.check2(crop, prof)
            rows.append({"view": view, "file": os.path.basename(f), "is_reference": ex is not None,
                         "pos": pos, "neg": neg, "check1": c1,
                         "check2": {r["region"]: (r.get("dE76"), r["result"]) for r in c2["regions"]}})
        prop = {}
        # threshold set: whole-character views only. The hands insert is not a character crop, and the mouth
        # chart views are near copies of the expression references (they would inflate the positives).
        used = [r for r in rows if r["view"] != "hands" and not r["view"].startswith("mouth_")]
        for r in rows:
            r["in_threshold_set"] = r in used
        for m in ("dinov2-base", "clip-vit-l-14-laion2b"):
            P = np.array([r["pos"][m] for r in used])
            N = np.array([r["neg"][m] for r in rows])
            p5 = float(np.percentile(P, 5))
            prop[m] = {"positives_n": len(P), "pos_min": round(float(P.min()), 4), "pos_p5": round(p5, 4),
                       "pos_median": round(float(np.median(P)), 4), "neg_max": round(float(N.max()), 4),
                       "neg_median": round(float(np.median(N)), 4), "proposed_threshold": round(p5, 3),
                       "margin_over_neg_max": round(p5 - float(N.max()), 4),
                       "views_below_proposed": [r["view"] for r in used if r["pos"][m] < p5]}
        c1 = [r["check1"] for r in rows]
        report["leads"][lead] = {
            "identity": prop,
            "check1_summary": {"pass": sum(c["result"] == "PASS" for c in c1), "fail": sum(c["result"] == "FAIL" for c in c1),
                               "not_visible": sum(c["result"] == "NOT_VISIBLE" for c in c1),
                               "failing_views": [(r["view"], r["check1"].get("dE76"), r["check1"].get("dhue"), r["check1"].get("measured"))
                                                 for r in rows if r["check1"]["result"] == "FAIL"]},
            "views": rows}
    os.makedirs(LOGDIR, exist_ok=True)
    out = os.path.join(LOGDIR, f"calibration_{time.strftime('%Y%m%d_%H%M%S')}.json")
    json.dump(report, open(out, "w", encoding="utf-8"), indent=1)
    for lead, r in report["leads"].items():
        print(f"== {lead}")
        for m, v in r["identity"].items():
            print(f"  {m:24s} pos min {v['pos_min']:.3f} p5 {v['pos_p5']:.3f} med {v['pos_median']:.3f} | neg max {v['neg_max']:.3f} med {v['neg_median']:.3f} | margin {v['margin_over_neg_max']:+.3f} below: {v['views_below_proposed']}")
        print("  check1", {k: v for k, v in r["check1_summary"].items()})
    print(out)


if __name__ == "__main__":
    main()
