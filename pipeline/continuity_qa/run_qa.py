r"""Run Continuity QA on one shot (JAY-9, plan 4.5).

Run: D:\studio_media\envs\comfy\python.exe -I run_qa.py <shot.mp4|frames_dir|image> --lead hollis [--bbox x,y,w,h]
         [--every 8] [--device cuda:0] [--shot-id E01_S012_T03]
Samples every 8th frame, crops the character (--bbox, else the whole frame minus a plain background),
runs checks 1-3, and checks 4-6 through the local vision model (vlm.py, Ollama qwen4:latest). A vision-model
check counts as a pass only after its evaluation is accepted (profile field vlm_accepted); a 'no' always fails.
Shot verdict: FAIL if any sampled frame fails a gating check; INCOMPLETE if any gating check did not run;
REVIEW if a check needs the Art Director's contact-sheet review (e.g. Mosh's sleeves in a non-upright frame, JAY-53);
PASS only if every gating check passed (or the item was not visible) on every sampled frame.
INCOMPLETE and FAIL shots are never published; a REVIEW shot is published only after the Art Director signs it off.
Checks 5 and 6 ask the one-detail questions in questions\<lead>.json; vlm.score() applies the pass rules.
Report: D:\studio_media\logs\continuity_qa\shots\<shot-id>__<lead>.json
"""
import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402

import vlm  # noqa: E402

OUT = r"D:\studio_media\logs\continuity_qa\shots"
WHO = {"hollis": "Hollis, a tabby cat woman", "mosh": "Mosh, a raccoon man"}


def vlm_gate(name, c, prof, qstatus=None):
    """A vision-model check gates only after its evaluation is accepted (profile field vlm_accepted[name] true).
    Checks 5 and 6 also need questions built from v1.0 Bibles: while questions\\<lead>.json "status" starts with
    DRAFT (draft Bibles, JAY-53), a PASS stays INCOMPLETE even when accepted. A FAIL still fails the shot."""
    if c["result"] in ("PASS", "NOT_VISIBLE", "SKIPPED"):
        if not prof.get("vlm_accepted", {}).get(name):
            c = dict(c, result="INCOMPLETE", measured_result=c["result"], note="vision-model check not yet accepted for gating")
        elif qstatus is not None and str(qstatus).upper().startswith("DRAFT"):
            c = dict(c, result="INCOMPLETE", measured_result=c["result"], note="questions are from draft Bibles (not v1.0)")
    return c


def check4_summary(frames):
    """Art Director, JAY-61: show which frames had no proportion check and why, and say so when none had one."""
    c4 = [(f["frame"], f["checks"].get("check4", {})) for f in frames]
    measured = [i for i, c in c4 if c.get("measured_result", c.get("result")) in ("PASS", "FAIL")]
    reasons = {}
    for _, c in c4:
        for r in c.get("skipped_because", []):
            reasons[r] = reasons.get(r, 0) + 1
    return {"frames_measured": measured,
            "frames_skipped": [i for i, c in c4 if c.get("measured_result", c.get("result")) == "SKIPPED"],
            "skip_reasons": reasons,
            "no_frame_measured": not measured,
            "shoulder_review_frames": [i for i, c in c4
                                       if (c.get("advisory") or {}).get("shoulder_width_over_head_width", {}).get("flag") == "review"]}


def pixel_m_o2a(crop, prof, qs, ans):
    """M-O2a by the measured pixel check (forearm_pixel.py), Art Director JAY-231 comment 41456648, 13 Dec 2026.
    Runs only when the framing step left M-O2a visible. The vision-model answer is kept as raw_answer.
    PASS -> yes, FAIL -> no, REVIEW -> review (eye check, never a pass). If forearm_pixel.py no longer matches the
    sha256 recorded at adoption (questions\\mosh.json, M-O2a pixel_check), a PASS becomes REVIEW."""
    import forearm_pixel as fp
    x = next((x for x in qs if x["id"] == "M-O2a"), None)
    a = ans.get("M-O2a")
    if x is None or not x.get("pixel_check") or a is None or a.get("answer") == "not_visible":
        return ans, None
    cfg = x["pixel_check"]
    th = dict(cfg["thresholds"], raised_review=cfg.get("raised_review", True))
    sha = file_sha(os.path.join(HERE, "forearm_pixel.py"))
    res = fp.check(crop, prof, th)
    for arm in res["arms"]:
        arm.pop("_masks", None)
    verdict = res["result"]
    note = None
    if sha != cfg.get("sha256") and verdict == "PASS":
        verdict, note = "REVIEW", "forearm_pixel.py changed since adoption (sha256 mismatch): PASS held as REVIEW"
    out = dict(ans)
    out["M-O2a"] = dict(a, raw_answer=a.get("answer"), answer={"PASS": "yes", "FAIL": "no"}.get(verdict, "review"),
                        override=f"pixel check {verdict}")
    info = {"result": verdict, "measured_result": res["result"], "arms": res["arms"], "vlm_box": res["vlm"],
            "thresholds": th, "status": cfg.get("status"), "version": fp.VERSION, "sha256": sha,
            "sha256_adopted": cfg.get("sha256"), **({"note": note} if note else {})}
    return out, info


def file_sha(p):
    if os.path.isdir(p):
        return None
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("--lead", required=True, choices=["hollis", "mosh"])
    ap.add_argument("--bbox", help="x,y,w,h of the character in the frame (from the layout or the vision model)")
    ap.add_argument("--every", type=int, default=8)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--shot-id")
    ap.add_argument("--no-vlm", action="store_true", help="skip checks 4-6 (the shot is then INCOMPLETE)")
    a = ap.parse_args()
    prof = json.load(open(os.path.join(HERE, "profiles", f"{a.lead}.json"), encoding="utf-8"))
    qset = vlm.load_questions(a.lead)
    emb = q.Embedder(a.device)
    _, R = q.reference_embeddings(emb, prof)
    frames = []
    for i, img in q.sample_frames(a.shot, a.every):
        if a.bbox:
            x, y, w, h = map(int, a.bbox.split(","))
            crop = img.crop((x, y, x + w, y + h))
        else:
            crop = q.autocrop(img)
        e = {k: v[0] for k, v in emb.embed([crop]).items()}
        checks = {
            "check1": q.check1(crop, prof),
            "check2": q.check2(crop, prof),
            "check3": q.check3(e, R, prof),
        }
        if a.no_vlm:
            checks.update({c: {"result": "NOT_RUN", "note": "--no-vlm"} for c in ("check4", "check5", "check6")})
        else:
            c4 = vlm.check4(crop, WHO[a.lead], prof)
            # targets come from proportions.json, provisional until re-read on the v1.0 masters: while the profile
            # status is DRAFT an accepted check-4 PASS stays INCOMPLETE, as for checks 5-6 (JAY-9, 7 Dec 2026)
            checks["check4"] = vlm_gate("check4", c4, prof, prof.get("status", "DRAFT"))
            upright = (c4.get("framing") or c4.get("landmarks") or {}).get("upright")
            reg, rmeta = vlm.regions(crop, WHO[a.lead])  # framing step, region part (JAY-53)
            for c in ("check5", "check6"):  # one-detail questions, questions\<lead>.json (JAY-53)
                ans, meta = vlm.questions(crop, WHO[a.lead], qset[c])
                ans = vlm.apply_framing(qset[c], ans, reg)  # raw answer kept next to each override
                pix = None
                if a.lead == "mosh" and c == "check5":  # JAY-231: M-O2a decided by the pixel check, not the vision model
                    ans, pix = pixel_m_o2a(crop, prof, qset[c], ans)
                sizes, smeta = vlm.size_gate(qset[c], crop, WHO[a.lead])  # JAY-168: tail count gates only >= 300 px
                res, items, per_q = vlm.score(qset[c], ans, upright, sizes)
                checks[c] = vlm_gate(c, {"result": res, "items": items, "questions": per_q, "answers": ans,
                                         "upright": upright, "regions": reg, "regions_vlm": rmeta, "vlm": meta,
                                         **({"size_gate": sizes, "size_gate_vlm": smeta} if sizes else {}),
                                         **({"m_o2a_pixel": pix} if pix else {}),
                                         **({"advisory": {x["id"]: {"verdict": per_q.get(x["id"]), "note": x.get("advisory_note", "advisory, not gating")}
                                                          for x in qset[c] if x.get("role") == "advisory"}}
                                            if any(x.get("role") == "advisory" for x in qset[c]) else {})}, prof,
                                 qset.get("status", "DRAFT"))
        frames.append({"frame": i, "crop_size": crop.size, "checks": checks, "verdict": q.frame_verdict(checks)})
    vs = [f["verdict"] for f in frames]
    verdict = "FAIL" if "FAIL" in vs else ("INCOMPLETE" if "INCOMPLETE" in vs or not vs else
                                           "REVIEW" if "REVIEW" in vs else "PASS")
    # Art Director, JAY-168: a "too dark to judge colour" frame is not a pass. If no sampled frame passed check 1
    # (PASS or PASS_SHADED) and at least one was too dark, the shot goes to the Art Director's manual review.
    c1 = [f["checks"]["check1"] for f in frames]
    c1_dark_review = any(c.get("too_dark") for c in c1) and not any(c["result"] in ("PASS", "PASS_SHADED") for c in c1)
    if c1_dark_review and verdict == "PASS":
        verdict = "REVIEW"
    sid = a.shot_id or os.path.splitext(os.path.basename(a.shot.rstrip("\\/")))[0]
    rep = {"shot_id": sid, "lead": a.lead, "source": os.path.abspath(a.shot), "source_sha256": file_sha(a.shot),
           "every": a.every, "bbox": a.bbox, "profile_status": prof["status"],
           "vlm_model": None if a.no_vlm else {"name": vlm.MODEL, "digest": vlm.model_digest(), "options": vlm.OPTIONS},
           "profile_sources": prof["sources"], "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "verdict": verdict, "frames_sampled": len(frames),
           "frames_failed": [f["frame"] for f in frames if f["verdict"] == "FAIL"],
           "check4_summary": check4_summary(frames), "check1_dark_review": c1_dark_review, "frames": frames}
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{sid}__{a.lead}.json")
    json.dump(rep, open(p, "w", encoding="utf-8"), indent=1)
    print(verdict, f"{len(frames)} frames", p)


if __name__ == "__main__":
    main()
