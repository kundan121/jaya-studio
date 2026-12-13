r"""Promote the chosen stripe-free master candidate for a lead (JAY-16, 1 Dec 2026).
usage: promote_master.py hollis <sheets/ file name of the chosen candidate> "<why chosen>"

Copies the candidate to characters/<who>/master_nostripes/<who>_c036_nostripes_s<seed>.png (the approved pick stays untouched in
approved_pick/), writes SHA256.txt and MANIFEST.json there (source pick checksum, the logged instruction/seed/settings of the take,
the user's decision and the reason for the choice).
"""
import glob
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

who, cand, why = sys.argv[1], sys.argv[2], sys.argv[3]
D = rf"D:\youtube_channel\characters\{who}"
src = rf"{D}\sheets\{cand}"
pick = glob.glob(rf"{D}\approved_pick\*.png")[0]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


log = None
for ln in open(rf"{D}\sheets\log.jsonl", encoding="utf-8"):
    r = json.loads(ln)
    if r["file"] == cand:
        log = r
if log is None:
    sys.exit("candidate not found in sheets/log.jsonl")
seed = log["seed"]
out_dir = rf"{D}\master_nostripes"
os.makedirs(out_dir, exist_ok=True)
dst = rf"{out_dir}\{who}_c036_nostripes_s{seed}.png"
if os.path.exists(dst):
    sys.exit("already promoted: " + dst)
shutil.copy(src, dst)
man = {
    "what": "Stripe-free master: the user's approved pick with every stripe, spot and dark marking removed (Story Bible 3.1: one warm single tone).",
    "decision": "User answered 'Follow the Story Bible: no stripes' on the JAY-16 review card, 2026-12-01.",
    "approved_pick": os.path.basename(pick),
    "approved_pick_sha256": sha(pick),
    "master": os.path.basename(dst),
    "master_sha256": sha(dst),
    "made_by": "Qwen-Image-Edit-2511 fp8 (Apache-2.0), tool hollis_nostripes_master.py -> edit_view2.py",
    "take": log,
    "chosen_because": why,
    "promoted_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
json.dump(man, open(rf"{out_dir}\MANIFEST.json", "w", encoding="utf-8"), indent=1)
open(rf"{out_dir}\SHA256.txt", "w", encoding="utf-8").write(f"{man['master_sha256']}  {os.path.basename(dst)}\n{man['approved_pick_sha256']}  ../approved_pick/{os.path.basename(pick)}  (approved pick, for reference)\n")
print(dst)
print(man["master_sha256"])
