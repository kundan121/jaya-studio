r"""Seed training-set manifest for a lead, and the studio asset register rows (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I mk_manifest.py <hollis|mosh> [--register]

Reads characters/<who>/sheets/selected.json (view -> file) and writes
    characters/<who>/training_manifest.json   trigger word, one entry per selected image: file, SHA-256, group, caption
    characters/<who>/training_manifest.csv    the same as a table
Captions follow the Bible format  "<trigger>, <view or expression or pose>, plain grey background"  with the same wording
for the same thing. These images show the character on a plain background on purpose; background variety is added in
JAY-20 by compositing the approved sets.
--register  also adds/updates this lead's rows in D:\youtube_channel\asset_register.csv (other rows are left alone).
Nothing is copied or moved; the manifest points at the files in sheets/.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import mk_sheets as ms  # noqa: E402

ROOT = r"D:\youtube_channel\characters"
REG = r"D:\youtube_channel\asset_register.csv"
TRIGGER = {"hollis": "LEhollis", "mosh": "LEmosh"}
POSE_WORDS = {"running": "running", "jumping": "jumping", "falling": "falling backwards", "slipping": "slipping", "sneaking": "sneaking on tiptoe", "pointing": "pointing", "shrugging": "shrugging", "facepalming": "facepalming", "carrying": "carrying a box", "sitting": "sitting on a chair", "lying": "lying on the floor", "celebrating": "celebrating with both arms up"}
MOUTH_WORDS = {"closed": "mouth closed", "A-open": "mouth open wide", "E-wide": "wide grin showing teeth", "O-round": "small round open mouth", "M-pressed": "lips pressed together", "F-teeth": "upper teeth on the lower lip", "L-tongue": "tongue raised behind the upper teeth", "rest-smile": "gentle closed smile"}
VIEW_WORDS = {"turn_front": "front view, standing", "turn_34": "three-quarter view, standing", "turn_side": "side view, standing", "turn_back": "back view, standing", "hands": "close-up of both hands, open palm and fist"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def caption(view):
    if view in VIEW_WORDS:
        return VIEW_WORDS[view]
    if view.startswith("expr_"):
        return f"head and shoulders, {view.split('_', 2)[2]} expression"
    if view.startswith("pose_"):
        return "full body, " + POSE_WORDS[view.split("_", 2)[2]]
    if view.startswith("mouth_"):
        return "head and shoulders, " + MOUTH_WORDS[view.split("_", 1)[1]]
    raise KeyError(view)


def group(view):
    return view.split("_")[0] if view != "hands" else "hands"


def log_index(D):
    """file name -> logged settings (seed, denoise, source ...) from sheets/log.jsonl."""
    idx = {}
    p = rf"{D}\sheets\log.jsonl"
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8"):
            try:
                r = json.loads(ln)
                idx[r["file"]] = r
            except Exception:
                pass
    return idx


def produced_by(D, name, idx):
    base = name.replace("__pn", "")
    r = idx.get(name) or idx.get(base)
    if r:
        s = f"{r.get('model', 'Qwen-Image-Edit-2511')} seed {r.get('seed')} steps {r.get('steps')} cfg {r.get('cfg')} denoise {r.get('denoise', 1.0)} src {r.get('source')}"
        return s + (" + garment colour normalisation (palette_norm.jsonl)" if "__pn" in name else "")
    return "see sheets/log.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=list(TRIGGER))
    ap.add_argument("--register", action="store_true")
    a = ap.parse_args()
    who = a.who
    D = rf"{ROOT}\{who}"
    sel = json.load(open(rf"{D}\sheets\selected.json", encoding="utf-8"))
    views = ms_views()
    missing = [v for v in views if v not in sel]
    if missing:
        sys.exit(f"selected.json is missing {len(missing)} views: {missing}")
    idx = log_index(D)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    imgs = []
    for v in views:
        f = sel[v]
        p = os.path.join(D, "sheets", f)
        imgs.append(dict(view=v, group=group(v), file=f"sheets/{f}", sha256=sha(p), caption=f"{TRIGGER[who]}, {caption(v)}, plain grey background", produced_by=produced_by(D, f, idx)))
    man = dict(lead=who, trigger=TRIGGER[who], created_utc=now, note="Seed set from the selected model-sheet views. Plain backgrounds by design; JAY-20 adds background variety by compositing. Draft until the Bible is approved; the creative-pass masters replace the front, three-quarter, side and back views.", images=imgs)
    json.dump(man, open(rf"{D}\training_manifest.json", "w", encoding="utf-8"), indent=1)
    with open(rf"{D}\training_manifest.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["view", "group", "file", "sha256", "caption"])
        for r in imgs:
            w.writerow([r["view"], r["group"], r["file"], r["sha256"], r["caption"]])
    print(f"{who}: manifest with {len(imgs)} images, trigger {TRIGGER[who]}")
    if a.register:
        register(who, D, imgs, idx, now)


def ms_views():
    return [k for k, _ in ms.TURN] + ms.EXPR + ms.POSE + ["hands"] + ms.MOUTH


def register(who, D, imgs, idx, now):
    cols = ["asset_id", "kind", "character", "version", "state", "path", "sha256", "bytes", "created_utc", "produced_by", "licence", "backed_up", "notes"]
    rows = []

    def add(aid, kind, path, produced, notes="", state="draft"):
        rows.append(dict(asset_id=aid, kind=kind, character=who, version=("v1.0-draft rev 2" if who == "hollis" else "v1.0-draft"), state=state, path=path, sha256=sha(path), bytes=os.path.getsize(path),
                         created_utc=datetime.fromtimestamp(os.path.getmtime(path), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), produced_by=produced,
                         licence="Qwen-Image / Qwen-Image-Edit-2511: Apache-2.0 (licence_register.csv)", backed_up="no", notes=notes))

    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    add(f"{who}:approved_pick", "concept", pick, "Qwen-Image fp8 concept batch; chosen by the user 2026-11-30 (see gen_concepts_painterly.py, concepts_painterly/log.jsonl)", "User-approved concept. Never modified.", "approved")
    for nm in ("head", "full", "land"):
        p = rf"{D}\refs\{who}_{nm}_ref.png"
        if os.path.exists(p):
            add(f"{who}:ref_{nm}", "reference", p, ("derived from the stripe-free master (mk_refs.py --master / mk_land_ref.py)" if glob.glob(rf"{D}\master_nostripes\*.png") else "derived from the approved pick (mk_refs.py / mk_land_ref.py)"), "Edit source image")
    for m in glob.glob(rf"{D}\master_nostripes\*.png"):
        add(f"{who}:master_nostripes", "reference", m, "Qwen-Image-Edit-2511 edit of the approved pick: stripes removed (tools/hollis_nostripes_master.py; user decision 2026-12-01)", "Stripe-free master: the base of every Hollis view. The approved pick is untouched.")
    for r in imgs:
        p = os.path.join(D, r["file"].replace("/", os.sep))
        add(f"{who}:sheet:{r['view']}", "model_sheet_view", p, produced_by(D, os.path.basename(p), idx), r["caption"])
    for nm in ("palette.json", "proportions.json", "training_manifest.json", "training_manifest.csv"):
        p = rf"{D}\{nm}"
        if os.path.exists(p):
            add(f"{who}:{nm}", "measured_data" if nm.endswith(".json") and "manifest" not in nm else "manifest", p, "tools/ (measured, not typed)")
    for p in sorted(glob.glob(rf"{D}\model_sheet\*.jpg")):
        add(f"{who}:model_sheet:{os.path.basename(p)}", "model_sheet", p, "mk_sheets.py from the selected views")
    old = []
    if os.path.exists(REG):
        with open(REG, encoding="utf-8", newline="") as fh:
            old = list(csv.DictReader(fh))
    mine = {r["asset_id"] for r in rows}
    keep = [r for r in old if r.get("asset_id") not in mine]
    with open(REG, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in keep + rows:
            w.writerow({c: r.get(c, "") for c in cols})
    print(f"asset register: {len(rows)} rows for {who} written, {len(keep)} other rows kept -> {REG}")


if __name__ == "__main__":
    main()
