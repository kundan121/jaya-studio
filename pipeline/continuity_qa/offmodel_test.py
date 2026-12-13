r"""Off-model test: score the archived stripe-free Hollis views (a real design drift) against the current Hollis
references, to show what check 3 (identity) alone can and cannot catch (JAY-9). Read-only on the archive.

Run: D:\studio_media\envs\comfy\python.exe -I offmodel_test.py [--device cuda:0]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402

ARCH = r"D:\youtube_channel\characters\hollis\_archive_v2_nostripes\sheets"

ap = argparse.ArgumentParser()
ap.add_argument("--device", default="cuda:0")
a = ap.parse_args()
prof = json.load(open(os.path.join(HERE, "profiles", "hollis.json"), encoding="utf-8"))
emb = q.Embedder(a.device)
_, R = q.reference_embeddings(emb, prof)
sel = json.load(open(os.path.join(ARCH, "selected.json"), encoding="utf-8"))
rows = []
for k, v in sel.items():
    if k.startswith("_") or not isinstance(v, str) or k == "hands" or k.startswith("mouth_"):
        continue
    e = {m: x[0] for m, x in emb.embed([q.autocrop(Image.open(os.path.join(ARCH, v)))]).items()}
    s = q.check3(e, R, prof)["max_similarity"]
    rows.append((k, s["dinov2-base"], s["clip-vit-l-14-laion2b"]))
    print(f"{k:22s} dino {s['dinov2-base']:.3f} clip {s['clip-vit-l-14-laion2b']:.3f}")
c = np.array([r[2] for r in rows])
d = np.array([r[1] for r in rows])
print(f"stripe-free Hollis vs tabby refs: n {len(rows)}  clip min {c.min():.3f} med {np.median(c):.3f} max {c.max():.3f} | dino min {d.min():.3f} med {np.median(d):.3f}")
