r"""Validation for prop_check.py (JAY-9, 13 Dec 2026). Labels below were set BY EYE from contact sheets before any run
(tmp\kfqa\prop_eval\left_*.jpg, prop_gt_*.jpg). 'missing' = the notice is gone; 'present' = clearly visible;
'ambiguous' = edge-on, partly hidden or held by a figure seen from behind (a REVIEW or PASS is acceptable there).
Bar: no 'missing' frame PASSes, no 'present' frame FAILs.
usage: python -I eval_prop.py --out <jsonl>            (calls the vision model, stores features)
       python -I eval_prop.py --reuse <jsonl>          (re-applies the current thresholds, no vision-model calls)"""
import argparse, glob, json, os, re, sys
from collections import Counter
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prop_check as pc  # noqa: E402

ROOT = r"D:\studio_media\tmp\kfqa"
AMBIG = {("620206", 48), ("620206", 64), ("620201", 96), ("620201", 112), ("620205", 80), ("620205", 96), ("620205", 112)}
MISSING = {("620206", f) for f in (72, 80, 88, 96, 104, 112, 120)}


def frames():
    fs = (glob.glob(ROOT + r"\vframes_k403cAtwo\v3_two_chars\*.png") + glob.glob(ROOT + r"\vframes_k403cAtwo_s620206_8\v3_two_chars\*.png")
          + glob.glob(ROOT + r"\vframes_k403cAtwo_trimclip\v3_two_chars\*.png"))
    out = []
    for p in sorted(fs):
        s, f = re.search(r"_s(\d+)_", p).group(1), int(re.search(r"_(\d+)_\.png$", p).group(1))
        k = (s, f)
        lab = "missing" if k in MISSING and "trim" not in p else "ambiguous" if k in AMBIG and "trim" not in p else "present"
        out.append((p, ("trim_" if "trim" in p else "") + s, f, lab))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--reuse")
    a = ap.parse_args()
    rows = []
    if a.reuse:
        for line in open(a.reuse, encoding="utf-8"):
            r = json.loads(line)
            r["result"], r["reason"] = pc.verdict(r["vlm_present"] and r["box_px"] is not None, r)
            rows.append(r)
    else:
        with open(a.out, "a", encoding="utf-8") as f:
            for p, s, fr, lab in frames():
                r = {"image": p, "seed": s, "frame": fr, "label": lab, **pc.check(Image.open(p), pc.PROPS["notice"])}
                f.write(json.dumps(r) + "\n"); rows.append(r)
                print(s, fr, lab, r["result"], r["reason"], r["paper_px"], r["ink_frac"], r["edge_d"], flush=True)
    t = Counter((r["label"], r["result"]) for r in rows)
    print("\nlabel      PASS REVIEW FAIL")
    for lab in ("present", "ambiguous", "missing"):
        print(f"{lab:10} {t[(lab, 'PASS')]:4} {t[(lab, 'REVIEW')]:6} {t[(lab, 'FAIL')]:4}")
    bad = [r for r in rows if (r["label"] == "missing" and r["result"] == "PASS") or (r["label"] == "present" and r["result"] == "FAIL")]
    print("bar violations:", [(r["seed"], r["frame"], r["label"], r["result"], r["reason"], r["paper_px"], r["ink_frac"]) for r in bad])


if __name__ == "__main__":
    main()
