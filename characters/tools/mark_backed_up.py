r"""Set backed_up in D:\youtube_channel\asset_register.csv from a real restic snapshot (JAY-16, 1 Dec 2026).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mark_backed_up.py [--snapshot latest] [--dry-run]

For every register row whose file is under D:\youtube_channel, the row is marked backed up ONLY IF the snapshot lists that file with the
same size AND the file on disk still has the SHA-256 recorded in the register (so the snapshot holds the registered version, not a later
edit). Anything else is set to 'no' (or left 'no') and is listed. Files on the media drive (D:\studio_media) are not in this backup and
stay 'no'. Format written: yes (restic <8 hex of snapshot>, <date>).
Needs restic (on PATH) and the repository E:\jaya_studio_backup\restic-repo (no password, by design).
"""
import csv
import hashlib
import json
import os
import subprocess
import sys

REG = r"D:\youtube_channel\asset_register.csv"
REPO = r"E:\jaya_studio_backup\restic-repo"
CACHE = r"D:\studio_media\tmp\restic-cache"
ROOT = "D:\\youtube_channel\\"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    snap = "latest"
    if "--snapshot" in sys.argv:
        snap = sys.argv[sys.argv.index("--snapshot") + 1]
    dry = "--dry-run" in sys.argv
    env = dict(os.environ)
    env.setdefault("LOCALAPPDATA", os.path.join(os.environ.get("USERPROFILE", r"C:\Users\PC"), "AppData", "Local"))
    base = ["restic", "-r", REPO, "--insecure-no-password", "--cache-dir", CACHE]
    r = subprocess.run(base + ["snapshots", snap, "--json"], capture_output=True, text=True, env=env)
    if r.returncode != 0:
        sys.exit("restic snapshots failed: " + r.stderr[-300:])
    s = json.loads(r.stdout)[-1]
    sid, when = s["short_id"], s["time"][:10]
    r = subprocess.run(base + ["ls", snap, "--json"], capture_output=True, text=True, env=env, timeout=600)
    if r.returncode != 0:
        sys.exit("restic ls failed: " + r.stderr[-300:])
    inside = {}
    for ln in r.stdout.splitlines():
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if o.get("type") == "file":
            inside[o["path"].lower()] = o["size"]
    with open(REG, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    yes = no = 0
    notes = []
    for row in rows:
        p = row["path"]
        if not p.lower().startswith(ROOT.lower()):
            row["backed_up"] = "no"
            no += 1
            continue
        key = "/" + p[0].upper() + "/" + p[3:].replace("\\", "/")
        key = key.lower()
        ok = False
        if os.path.exists(p) and key in inside and inside[key] == os.path.getsize(p) and sha(p) == row["sha256"]:
            ok = True
        if ok:
            row["backed_up"] = f"yes (restic {sid}, {when})"
            yes += 1
        else:
            row["backed_up"] = "no"
            no += 1
            notes.append(row["asset_id"])
    print(f"snapshot {sid} ({when}): {yes} rows backed up, {no} not")
    if notes:
        print("in scope but not matched (changed since the snapshot, missing, or checksum differs):", notes[:20], "..." if len(notes) > 20 else "")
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
