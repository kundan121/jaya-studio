r"""JAY-6, 7 Dec 2026: asset register update for the Hollis tabby restore (owner card 8f6d0c49, option tabby_restore).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 _jay6_register_tabby.py [--dry-run]
1. Every current 'hollis:' row except hollis:approved_pick -> 'hollis-v2-nostripes:', path moved per _archive_v2_nostripes\MOVE_LOG.csv
   (the stripe-free master stays where it is), checksum re-verified, state superseded.
2. For every 'hollis-v1-tabby:' row whose file was copied back (MOVE_LOG.csv 'copy' rows), a NEW 'hollis:' row for the working copy,
   checksum verified against the copy. The 'hollis-v1-tabby:' rows stay as the archive record. No row is deleted.
"""
import csv, hashlib, os, sys

REG = r"D:\youtube_channel\asset_register.csv"
H = r"D:\youtube_channel\characters\hollis"
V2 = H + r"\_archive_v2_nostripes"
NOTE_V2 = "Superseded 2026-12-07: the owner chose to keep the tabby stripes (JAY-6 card 8f6d0c49). Stripe-free draft archived, never used for training."
NOTE_V3 = "Restored 2026-12-07 from _archive_v1_tabby (owner chose the tabby design on JAY-6, card 8f6d0c49). Draft until the Bible is approved."


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    dry = "--dry-run" in sys.argv
    log = list(csv.DictReader(open(V2 + r"\MOVE_LOG.csv", encoding="utf-8-sig")))
    moved = {r["from"].lower(): r["to"] for r in log if r["action"] == "move"}
    copied = {r["from"].lower(): r["to"] for r in log if r["action"] == "copy"}
    with open(REG, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    if any(r["asset_id"].startswith("hollis-v2-nostripes:") for r in rows):
        sys.exit("already done: hollis-v2-nostripes rows exist")
    bad, n2, new = 0, 0, []
    for r in rows:
        if not r["asset_id"].startswith("hollis:") or r["asset_id"] == "hollis:approved_pick":
            continue
        p = moved.get(r["path"].lower(), r["path"])  # master_nostripes was not moved
        if not os.path.exists(p) or sha(p) != r["sha256"]:
            print("CHECK FAILED v2:", r["asset_id"], p); bad += 1
        r.update(asset_id="hollis-v2-nostripes:" + r["asset_id"][7:], path=p, state="superseded", version="v1.0-draft rev 2 (stripe-free)",
                 notes=(r["notes"] + " | " if r["notes"] else "") + NOTE_V2)
        n2 += 1
    for r in rows:
        if not r["asset_id"].startswith("hollis-v1-tabby:"):
            continue
        p = copied.get(r["path"].lower())
        if not p:
            continue
        if sha(p) != r["sha256"]:
            print("CHECK FAILED v3:", r["asset_id"], p); bad += 1
        n = dict(r)
        n.update(asset_id="hollis:" + r["asset_id"][len("hollis-v1-tabby:"):], path=p, state="draft", version="v1.0-draft rev 3 (tabby restored)",
                 bytes=str(os.path.getsize(p)), backed_up="no", notes=NOTE_V3)
        new.append(n)
    print(f"v2 rows superseded: {n2}; tabby working rows added: {len(new)}; failed checks: {bad}")
    if bad or dry:
        print("not written" + (" (dry run)" if dry else ""))
        return
    tmp = REG + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows + new)
    os.replace(tmp, REG)
    print("register written")


if __name__ == "__main__":
    main()
