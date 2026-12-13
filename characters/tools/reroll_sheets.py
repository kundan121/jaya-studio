"""Re-roll off-model model-sheet views for one lead (JAY-16).

usage (ComfyUI venv python):
    reroll_sheets.py <hollis|mosh> <port> [--wait] [--plan] [--takes 3] [--thr 8] [--accept 4]

Why: Qwen-Image-Edit-2511 drifts the garment colour on roughly a quarter of takes. After a lead's
41-view batch is finished this re-rolls
  - every view whose garment colour is off (palette_check dE > --thr vs the approved pick), and
  - a short per-lead list of manual fixes (geometry the colour check cannot see),
using new seeds and a stricter colour-lock sentence.

Safety: nothing is overwritten or deleted. Each take is a new file in sheets/ tagged <view>__rrN and
edit_view.py logs its seed and settings to sheets/log.jsonl. Progress goes to sheets/rerolls.json.
Final picks are made by the Art Director by eye and recorded in sheets/selected.json (not written here).

--wait  poll until all 41 views are logged, then start.
--plan  print what would be re-rolled and exit (no GPU use).
Colour views stop early at the first take with dE <= --accept; manual views always run all --takes.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, r"D:\youtube_channel\characters\tools")  # python -I drops the script dir from sys.path
import palette_check as pc  # noqa: E402

TOTAL_VIEWS = 41  # 4 turnaround + 16 expressions + 12 poses + 1 hands + 8 mouth
EDIT = r"D:\youtube_channel\characters\tools\edit_view.py"
FN = re.compile(r"^(?P<who>[a-z]+)_(?P<tag>.+)_s(?P<seed>\d+)\.png$")
KEEP = "Keep the exact same character, outfit, colours, painterly style, plain light grey background, full body unless stated."
LOCK = {
    "mosh": "Colour lock: the hoodie must be exactly the same mustard yellow (#ECB358) as the input image, not brighter and not more saturated. Do not re-light or recolour anything.",
    "hollis": "Colour lock: the cardigan must be exactly the same dark forest green (#2E442F) as the input image, not lighter and not more saturated. Do not re-light or recolour anything.",
}
# geometry problems seen by eye in the first pass (view key -> replacement instruction)
MANUAL = {
    "hollis": {
        "turn_34": "Rotate the character about 45 degrees: whole body AND head in three-quarter view, face in three-quarter profile, nose pointing toward the right of the image, standing, arms relaxed, neutral expression.",
        "turn_side": "Pure side profile view: the character faces the right edge of the image, body AND head in full profile with only one eye visible, standing, arms relaxed, neutral expression.",
        "expr_02_angry": "Head and shoulders close-up, front view, angry expression. The cardigan sits normally on both shoulders and hangs open as in the input image, not slipping off.",
    },
    "mosh": {},
}


def rows_of(who):
    """Log rows; skips a half-written last line (the batch may be appending while we poll)."""
    lg = rf"D:\youtube_channel\characters\{who}\sheets\log.jsonl"
    out = []
    if os.path.exists(lg):
        for line in open(lg, encoding="utf-8"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def view_key(row):
    m = FN.match(row["file"])
    return m.group("tag") if m else None


def base_views(who):
    ks = {view_key(r) for r in rows_of(who)}
    return {k for k in ks if k and "__rr" not in k and not k.startswith("test")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("port", type=int)
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--takes", type=int, default=3)
    ap.add_argument("--thr", type=float, default=8.0)
    ap.add_argument("--accept", type=float, default=4.0)
    a = ap.parse_args()

    who = a.who
    D = rf"D:\youtube_channel\characters\{who}"
    spec = pc.MASKS[who]
    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    ref_rgb, _ = pc.garment(pick, spec)
    ref_lab = pc.lab(ref_rgb)

    def dE(path):
        c, _ = pc.garment(path, spec)
        return None if c is None else float(((pc.lab(c) - ref_lab) ** 2).sum() ** 0.5)

    if a.wait and not a.plan:
        t0 = time.time()
        while len(base_views(who)) < TOTAL_VIEWS:
            if time.time() - t0 > 6 * 3600:
                sys.exit("gave up waiting for the batch (6 h)")
            time.sleep(60)
        print(f"batch complete ({len(base_views(who))} views), starting re-rolls", flush=True)

    # original instruction per view = first non-reroll take in the log
    instr0 = {}
    for r in rows_of(who):
        k = view_key(r)
        if k and "__rr" not in k and not k.startswith("test") and k not in instr0:
            instr0[k] = r["instruction"]

    flagged = {}
    for f in sorted(glob.glob(rf"{D}\sheets\{who}_*.png")):
        m = FN.match(os.path.basename(f))
        if not m or "__rr" in m.group("tag") or m.group("tag").startswith("test"):
            continue
        d = dE(f)
        if d is not None and d > a.thr:
            flagged[m.group("tag")] = round(d, 1)

    manual = MANUAL[who]
    plan = {}
    for k in list(flagged) + [k for k in manual if k not in flagged]:
        if k in manual:
            plan[k] = f"{manual[k]} {KEEP} {LOCK[who]}"
        elif k in instr0:
            plan[k] = f"{instr0[k]} {LOCK[who]}"
    print(f"{who}: colour-flagged {flagged}; manual {list(manual)}; {len(plan)} views to re-roll, <= {a.takes} takes each", flush=True)
    if a.plan:
        for k, v in plan.items():
            print(f"  {k}: {v[:110]}...")
        sys.exit(0)

    report = {"who": who, "thr": a.thr, "accept": a.accept, "ref_garment": pc.hexof(ref_rgb), "flagged_first_pass": flagged, "views": {}}

    def save():
        json.dump(report, open(rf"{D}\sheets\rerolls.json", "w", encoding="utf-8"), indent=1)

    for key, instr in plan.items():
        takes = report["views"].setdefault(key, [])
        for n in range(1, a.takes + 1):
            tag = f"{key}__rr{n}"
            try:
                r = subprocess.run([sys.executable, EDIT, who, tag, instr, "--port", str(a.port)], capture_output=True, text=True, timeout=1800)
            except subprocess.TimeoutExpired:
                takes.append({"take": n, "error": "timeout 30 min"})
                save()
                continue
            lines = [ln for ln in r.stdout.strip().splitlines() if ln.strip()]
            name = lines[-1] if lines and lines[-1].endswith(".png") else None
            if r.returncode != 0 or not name:
                takes.append({"take": n, "error": (r.stdout + r.stderr)[-400:]})
                save()
                continue
            d = dE(rf"{D}\sheets\{name}")
            takes.append({"take": n, "file": name, "dE": None if d is None else round(d, 1)})
            save()
            print(f"{key} take {n}: {name} dE={takes[-1]['dE']}", flush=True)
            if key not in manual and d is not None and d <= a.accept:
                break  # good colour match, stop early
    print("re-rolls complete", flush=True)
