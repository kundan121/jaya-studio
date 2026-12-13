r"""Summary of forearm_eval_<tag>.jsonl: per-arm metric distributions per set (recomputed from the stored band
medians with the current forearm_pixel.score_arm), and the frame verdict table for given thresholds.
usage: python.exe -I summarise_forearm.py <tag> [--step S --fur F --paw P [--de shade|plain]] [--rows]"""
import argparse, json, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forearm_pixel as fp  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--step", type=float); ap.add_argument("--fur", type=float)
ap.add_argument("--paw", type=float); ap.add_argument("--de", default="shade"); ap.add_argument("--rows", action="store_true")
ap.add_argument("--raised", action="store_true", help="apply the (b) raised-arm REVIEW rule")
a = ap.parse_args()
rs = [json.loads(l) for l in open(rf"D:\studio_media\logs\continuity_qa\forearm_eval_{a.tag}.jsonl", encoding="utf-8")]
th = {"min_step_L": a.step, "fur_max_dE": a.fur, "paw_max_dE": a.paw, "dE": a.de, "raised_review": a.raised}
for s in ("bible", "dark", "clip"):
    arms = [fp.score_arm(x["measure"], {}) for r in rs if r["set"] == s for x in r["arms"] if x["measure"].get("found")]
    nf = sum(1 for r in rs if r["set"] == s for x in r["arms"] if not x["measure"].get("found"))
    if not arms: continue
    for k in ("step_L", "L_forearm", "L_paw", "dE_fur", "dE_fur_shade", "dE_paw", "dE_paw_shade"):
        v = sorted(x[k] for x in arms)
        print(f"{s:5s} {k:12s} n={len(v)} min {v[0]:6.1f} p10 {v[len(v)//10]:6.1f} med {st.median(v):6.1f} p90 {v[9*len(v)//10]:6.1f} max {v[-1]:6.1f}")
    print(f"{s:5s} arms not found: {nf}")
    whys = {}
    for r in rs:
        if r["set"] != s: continue
        for x in r["arms"]:
            if not x["measure"].get("found"):
                w = x["measure"].get("why", "").split(":")[0].split("(")[0].strip(); whys[w] = whys.get(w, 0) + 1
    print(f"{s:5s} not-found reasons: {whys}")
    print(f"{s:5s} frames with no arm box: {sum(1 for r in rs if r['set'] == s and not r['arms'])}")
REG = json.load(open(r"D:\studio_media\logs\continuity_qa\forearm_bible_regions.json", encoding="utf-8"))


def in_frame(r):
    """framing step as in run_qa.py (M-O2a frame_regions: forearms)"""
    if r["set"] in ("bible", "dark"):
        return REG.get(r["id"], {}).get("forearms", True)
    return (r.get("vlm_m_o2a") or {}).get("forearms_in_frame", True) is not False


if a.step is not None:
    tab = {}
    for r in rs:
        arms = [dict(x, score=fp.score_arm(x["measure"], th)) for x in r["arms"]]
        res = fp.frame_result(arms) if in_frame(r) else "NOT_VISIBLE"
        v = (r.get("vlm_m_o2a") or {}).get("verdict")
        tab.setdefault(r["set"], {}).setdefault(res, []).append((r["id"], v, [(x["which"][:1], x["score"].get("step_L"), x["score"].get("dE_fur_shade"), x["score"].get("dE_paw_shade"), x["score"].get("fails") or x["score"].get("why"), x["score"].get("why") if x["score"].get("result") == "REVIEW" else None, (x["measure"].get("geometry") or {}).get("paw_above_cuff"), (x["measure"].get("geometry") or {}).get("paw_above_hem")) for x in arms]))
    for s, d in tab.items():
        print(s, {k: len(v) for k, v in d.items()})
        if s == "clip":
            cross = {}
            for k, v in d.items():
                for row in v: cross[(k, row[1])] = cross.get((k, row[1]), 0) + 1
            print("  clip pixel x vision-model M-O2a:", cross)
        if a.rows:
            for k, v in d.items():
                for row in v: print("   ", k, row)
