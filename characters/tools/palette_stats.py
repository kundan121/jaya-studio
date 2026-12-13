r"""Distribution of the garment palette check over every sheet image of a lead (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I palette_stats.py <hollis|mosh> [--json out.json]

Runs palette_check v2 (key-light tone, dE <= 8 and |hue| <= 6 deg against the approved pick) on every PNG in
characters/<who>/sheets/ and groups the results by kind: pass-1 takes, pass-2/3 takes (__v2), obsolete hex-quoted re-rolls
(__rr), garment-normalised copies (__pn). Used for the QA numbers in the Character Bible, so they are measured, not remembered.
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402


def kind(name):
    m = re.search(r"__(v2|rr\d*|pn)", name)
    return "pass1" if not m else ("v2" if m.group(1) == "v2" else "rr" if m.group(1).startswith("rr") else "pn")


def run(who):
    spec = pc.MASKS[who]
    pick = glob.glob(rf"D:\youtube_channel\characters\{who}\approved_pick\*.png")[0]
    ref = pc.garment_stats(pick, spec)
    rows = []
    for p in sorted(glob.glob(rf"D:\youtube_channel\characters\{who}\sheets\{who}_*.png")):
        name = os.path.basename(p)
        if "hands" in name:
            continue  # hands close-ups hold almost no garment
        st = pc.garment_stats(p, spec)
        cmp_ = pc.compare(st, ref) if st else None
        if not cmp_:
            continue
        rows.append(dict(file=name, kind=kind(name), dE=round(float(cmp_["dE_lit"]), 2), dh=round(float(cmp_["dh"]), 2), fail=bool(pc.verdict(cmp_))))
    return rows


def summarise(rows):
    out = {}
    for k in ("pass1", "v2", "rr", "pn"):
        r = [x for x in rows if x["kind"] == k]
        if not r:
            continue
        ok = [x["dE"] for x in r if not x["fail"]]
        bad = [x["dE"] for x in r if x["fail"]]
        out[k] = dict(n=len(r), passed=len(ok), failed=len(bad), max_dE_passed=max(ok) if ok else None, min_dE_failed=min(bad) if bad else None, max_dE_failed=max(bad) if bad else None)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rows = run(a.who)
    s = summarise(rows)
    print(json.dumps(s, indent=1))
    if a.json:
        json.dump(dict(who=a.who, summary=s, rows=rows), open(a.json, "w", encoding="utf-8"), indent=1)
