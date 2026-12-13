r"""Evaluate the vision model on checks 5 and 6 (JAY-9) before it is allowed to gate.

Run: D:\studio_media\envs\comfy\python.exe -I eval_vlm.py [--limit N] [--sets ...] [--legacy]
Default: the one-detail questions in questions\<lead>.json (JAY-53), scored by vlm.score() -> vlm_eval_1d_<time>.jsonl.
--legacy: the old combined checklist from the profile (the 7 Dec baseline, vlm_eval_20261207_042841.jsonl).
Sets (whole-character chosen views only, as in calibrate.py):
  pos_<lead>      the Bible's own chosen views: every answer should be yes or not_visible (a 'no' is a false fail)
  nostripes       archived stripe-free Hollis, check 6: should get a 'no' (a miss if all yes)
  neon_mosh       Mosh views with the hoodie pushed to neon yellow (made in memory), check 5: should get a 'no'
Output: D:\studio_media\logs\continuity_qa\vlm_eval_<time>.jsonl (one line per call, raw answer included) + summary.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402
import vlm  # noqa: E402
sys.path.insert(1, os.path.dirname(HERE))
import atexit  # noqa: E402
import gpu_release  # noqa: E402
# JAY-66: unload the vision model when the batch process ends (also for eval_check4*.py, which import this module)
atexit.register(gpu_release.ollama_unload, [vlm.MODEL], why=os.path.basename(sys.argv[0] or "eval"))

CH = r"D:\youtube_channel\characters"
WHO = {"hollis": "Hollis, a tabby cat woman", "mosh": "Mosh, a raccoon man"}


def views(sheets):
    sel = json.load(open(os.path.join(sheets, "selected.json"), encoding="utf-8"))
    return [(k, os.path.join(sheets, v)) for k, v in sel.items()
            if not k.startswith("_") and isinstance(v, str) and k != "hands" and not k.startswith("mouth_")]


def neon(img):
    a = np.asarray(img.convert("RGB")).astype(float)
    m = (a[..., 0] > 180) & (a[..., 1] > 130) & (a[..., 2] < 140) & (a[..., 0] - a[..., 2] > 70)
    a[m] = np.clip(a[m] * [1.05, 1.18, 0.45], 0, 255)
    return Image.fromarray(a.astype("uint8"))


def build_jobs():
    jobs = []
    for lead in WHO:
        for k, f in views(os.path.join(CH, lead, "sheets")):
            jobs += [("pos_" + lead, lead, k, f, "check5", None), ("pos_" + lead, lead, k, f, "check6", None)]
    for k, f in views(os.path.join(CH, "hollis", "_archive_v2_nostripes", "sheets")):
        jobs.append(("nostripes", "hollis", k, f, "check6", None))
    for k, f in views(os.path.join(CH, "mosh", "sheets")):
        if k.startswith(("turn_", "pose_")):
            jobs.append(("neon_mosh", "mosh", k, f, "check5", neon))
    return jobs


def one_detail(a):
    """One-detail questions (questions\\<lead>.json, JAY-53) scored by vlm.score(). For checks that have a
    review_if_not_upright question, the framing step (vlm.landmarks) is asked first for 'upright'."""
    qset = {l: vlm.load_questions(l) for l in WHO}
    jobs = [j for j in build_jobs() if j[0] in a.sets.split(",")]
    if a.limit:
        jobs = jobs[:a.limit]
    os.makedirs(r"D:\studio_media\logs\continuity_qa", exist_ok=True)
    tag = ("fs" if a.frame_step else "") + ("" if a.no_framing else "fr")
    out = rf"D:\studio_media\logs\continuity_qa\vlm_eval_1d{tag}_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    digest = vlm.model_digest()
    print(len(jobs), "calls ->", out, flush=True)
    res = []
    reg_cache = {}
    with open(out, "w", encoding="utf-8") as fo:
        for i, (s, lead, k, f, chk, tf) in enumerate(jobs):
            img = q.autocrop(Image.open(f).convert("RGB"))
            if tf:
                img = tf(img)
            qs = qset[lead][chk]
            upright, fmeta, reg, rmeta = None, None, None, None
            try:
                if any(x.get("review_if_not_upright") for x in qs):
                    fr, fmeta = vlm.landmarks(img, WHO[lead])
                    upright = fr["upright"]
                if not a.no_framing:
                    ck = (f, tf is not None)
                    if ck not in reg_cache:
                        reg_cache[ck] = vlm.regions(img, WHO[lead])
                    reg, rmeta = reg_cache[ck]
                ans, meta = vlm.questions(img, WHO[lead], qs, frame_step=a.frame_step)
                ans = vlm.apply_framing(qs, ans, reg)
                result, items, per_q = vlm.score(qs, ans, upright)
            except Exception as e:  # keep going; the error is logged
                ans, meta, result, items, per_q = None, {"error": repr(e)}, "ERROR", {}, {}
            r = {"set": s, "lead": lead, "view": k, "file": f, "check": chk, "upright": upright, "result": result,
                 "items": items, "questions": per_q, "answers": ans, "meta": meta, "framing_meta": fmeta,
                 "regions": reg, "regions_meta": rmeta, "digest": digest}
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
            fo.flush()
            res.append(r)
            bad = [qid for qid, v in per_q.items() if v in ("fail", "review")]
            ovr = [f"{qid}:{v.get('raw_answer')}" for qid, v in (ans or {}).items() if v.get("override")]
            print(i, s, k, chk, result, bad, "override", ovr, meta.get("eval_s"), flush=True)
    print("\nSUMMARY (one-detail)")
    for s in ("pos_hollis", "pos_mosh", "nostripes", "neon_mosh"):
        for chk in ("check5", "check6"):
            rs = [r for r in res if r["set"] == s and r["check"] == chk]
            if not rs:
                continue
            by = {}
            for r in rs:
                by.setdefault(r["result"], []).append(r["view"])
            qfail = {}
            for r in rs:
                for qid, v in r["questions"].items():
                    if v in ("fail", "review"):
                        qfail.setdefault(qid, []).append(r["view"])
            print(f"{s:11s} {chk}: " + "  ".join(f"{k2} {len(v)}" for k2, v in sorted(by.items())) + f"  (of {len(rs)})")
            for k2 in ("FAIL", "REVIEW", "ERROR", "INCOMPLETE"):
                if k2 in by:
                    print(f"    {k2}: {by[k2]}")
            for qid, v in sorted(qfail.items()):
                print(f"    {qid}: {len(v)} {v}")
            ov = {}
            for r in rs:
                for qid, v in (r["answers"] or {}).items():
                    if v.get("override"):
                        ov.setdefault(f"{qid} {v['raw_answer']}->{v['answer']}", []).append(r["view"])
            for k2, v in sorted(ov.items()):
                print(f"    override {k2}: {len(v)} {v}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sets", default="pos_hollis,pos_mosh,nostripes,neon_mosh")
    ap.add_argument("--frame-step", action="store_true", help="prompt v2: in-frame step before each answer (under test)")
    ap.add_argument("--no-framing", action="store_true", help="skip the framing-region overrides (one-detail v1 as run on 7 Dec)")
    ap.add_argument("--legacy", action="store_true", help="old combined checklist (profile check5_outfit/check6_markings)")
    a = ap.parse_args()
    if not a.legacy:
        return one_detail(a)
    prof = {l: json.load(open(os.path.join(HERE, "profiles", f"{l}.json"), encoding="utf-8")) for l in WHO}
    jobs = []
    for lead in WHO:
        for k, f in views(os.path.join(CH, lead, "sheets")):
            jobs += [("pos_" + lead, lead, k, f, "check5", None), ("pos_" + lead, lead, k, f, "check6", None)]
    for k, f in views(os.path.join(CH, "hollis", "_archive_v2_nostripes", "sheets")):
        jobs.append(("nostripes", "hollis", k, f, "check6", None))
    for k, f in views(os.path.join(CH, "mosh", "sheets")):
        if k.startswith(("turn_", "pose_")):
            jobs.append(("neon_mosh", "mosh", k, f, "check5", neon))
    jobs = [j for j in jobs if j[0] in a.sets.split(",")]
    if a.limit:
        jobs = jobs[:a.limit]
    os.makedirs(r"D:\studio_media\logs\continuity_qa", exist_ok=True)
    out = rf"D:\studio_media\logs\continuity_qa\vlm_eval_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    digest = vlm.model_digest()
    print(len(jobs), "calls ->", out, flush=True)
    res = []
    with open(out, "w", encoding="utf-8") as fo:
        for i, (s, lead, k, f, chk, tf) in enumerate(jobs):
            img = q.autocrop(Image.open(f).convert("RGB"))
            if tf:
                img = tf(img)
            items = prof[lead]["check5_outfit" if chk == "check5" else "check6_markings"]
            try:
                ans, meta = vlm.checklist(img, WHO[lead], items)
            except Exception as e:  # keep going; the error is logged
                ans, meta = None, {"error": repr(e)}
            r = {"set": s, "lead": lead, "view": k, "file": f, "check": chk, "answers": ans, "meta": meta, "digest": digest}
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
            fo.flush()
            res.append(r)
            nos = [j + 1 for j, x in enumerate(ans or []) if x["answer"] == "no"]
            print(i, s, k, chk, "no:", nos, meta.get("eval_s"), flush=True)
    print("\nSUMMARY")
    for s in ("pos_hollis", "pos_mosh", "nostripes", "neon_mosh"):
        for chk in ("check5", "check6"):
            rs = [r for r in res if r["set"] == s and r["check"] == chk and r["answers"]]
            if not rs:
                continue
            flagged = [r["view"] for r in rs if any(x["answer"] == "no" for x in r["answers"])]
            per_item = {}
            for r in rs:
                for j, x in enumerate(r["answers"]):
                    per_item.setdefault(j + 1, {"yes": 0, "no": 0, "not_visible": 0})[x["answer"]] += 1
            print(f"{s:11s} {chk}: {len(flagged)}/{len(rs)} views got a 'no'  per item {per_item}  flagged {flagged}")


if __name__ == "__main__":
    main()
