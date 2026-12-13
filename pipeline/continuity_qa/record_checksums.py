r"""Hash Continuity QA model weights, compare with the published Hugging Face LFS hash, append to model_checksums.csv.

Run: D:\studio_media\envs\comfy\python.exe -I record_checksums.py
Appends only the files not already in the register (JAY-9).
"""
import csv
import hashlib
import os

from huggingface_hub import HfApi

REG = r"D:\youtube_channel\model_checksums.csv"
QA = r"D:\studio_media\models\qa"
FILES = [
    ("facebook/dinov2-base", "f9e44c814b77203eaa57a6bdbbd535f21ede1415", "dinov2-base", "model.safetensors",
     "facebook/dinov2-base (model.safetensors)"),
    ("laion/CLIP-ViT-L-14-laion2B-s32B-b82K", "1627032197142fbe2a7cfec626f4ced3ae60d07a", "clip-vit-l-14-laion2b",
     "model.safetensors", "laion/CLIP-ViT-L-14-laion2B-s32B-b82K (model.safetensors)"),
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def main():
    with open(REG, encoding="utf-8", newline="") as f:
        have = {r["path"] for r in csv.DictReader(f)}
    api = HfApi()
    rows = []
    for repo, rev, d, fn, model in FILES:
        p = os.path.join(QA, d, fn)
        if p in have:
            print("already recorded:", p)
            continue
        local = sha256(p)
        pub = api.get_paths_info(repo, [fn], revision=rev)[0].lfs.sha256
        match = "yes" if pub == local else "NO"
        print(d, local, "matches published:", match)
        rows.append([p, str(os.path.getsize(p)), local, match,
                     f"HF {repo} rev {rev[:8]} (Hugging Face LFS oid via paths-info API, fetched 2026-12-07)",
                     "2026-12-07", model, "JAY-9"])
    if rows:
        with open(REG, "a", encoding="utf-8", newline="") as f:
            csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    main()
