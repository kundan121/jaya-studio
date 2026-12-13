r"""Mark the archived tabby-draft Hollis assets as superseded in D:\youtube_channel\asset_register.csv (JAY-16, 1 Dec 2026).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 register_supersede.py [--dry-run]

For every Hollis row except hollis:approved_pick: rename asset_id 'hollis:' -> 'hollis-v1-tabby:', point path at the file's new place under
characters/hollis/_archive_v1_tabby/, check that the SHA-256 recorded in the register still matches the archived file (a check that the move
changed nothing), set state 'superseded', and add a note. Rows are never deleted. Other characters' rows are untouched.
"""
import csv
import hashlib
import os
import sys

REG = r"D:\youtube_channel\asset_register.csv"
H = r"D:\youtube_channel\characters\hollis"
A = H + r"\_archive_v1_tabby"
NOTE = "Superseded 2026-12-01: the tabby design was replaced by the stripe-free redesign (user decision on the JAY-16 review card). Archived, never used for training."


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def new_path(old):
    rel = old[len(H) + 1:]
    top = rel.split("\\")[0]
    if top in ("sheets", "refs", "model_sheet"):
        return rf"{A}\{rel}"
    if rel in ("palette.json", "proportions.json", "training_manifest.json", "training_manifest.csv"):
        return rf"{A}\{rel}"
    return None


def main():
    dry = "--dry-run" in sys.argv
    with open(REG, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    n_ok = n_bad = n_skip = 0
    for r in rows:
        if r["character"] != "hollis" or r["asset_id"] == "hollis:approved_pick" or not r["asset_id"].startswith("hollis:"):
            continue
        np_ = new_path(r["path"])
        if not np_ or not os.path.exists(np_):
            print("SKIP (no archived file):", r["asset_id"], r["path"])
            n_skip += 1
            continue
        same = sha(np_) == r["sha256"]
        if not same:
            print("SHA DIFFERS:", r["asset_id"])
            n_bad += 1
        r["asset_id"] = "hollis-v1-tabby:" + r["asset_id"][len("hollis:"):]
        r["path"] = np_
        r["state"] = "superseded"
        r["version"] = "v1.0-draft (tabby)"
        r["notes"] = (r["notes"] + " | " if r["notes"] else "") + NOTE + ("" if same else " NOTE: file checksum differs from the one recorded when the row was made.")
        n_ok += same
    print(f"superseded rows: {n_ok} verified, {n_bad} checksum differs, {n_skip} skipped")
    if dry:
        return
    tmp = REG + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, REG)
    print("register written")


if __name__ == "__main__":
    main()
