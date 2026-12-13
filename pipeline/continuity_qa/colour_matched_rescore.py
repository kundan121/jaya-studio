r"""Colour-matched re-score of saved video frames, checks 1 and 3 only (CPU, no VLM). JAY-9 / JAY-107 follow-up, 9 Dec 2026.

Question: does H3 Flash fail palette (check 1) only because its render is darker overall, which a normal
post colour grade would fix? Per clip (test + model + seed), one global L*a*b* mean/std transfer is fitted
from that clip's frame 0 to its start keyframe and applied unchanged to every frame of the clip. The saved
bboxes from the first scoring are reused. The same treatment is applied to the control model, so the
comparison stays fair.

Run: D:\studio_media\envs\comfy\python.exe -I colour_matched_rescore.py <scores.jsonl> <model> <out_dir> <out.jsonl>
H3 frames must stay under C:\work\studio_media_r2\eval_h3 (licence V.3: never training data).
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402

KF = {"v1_i2v_hollis": r"D:\studio_media\comfyui\input\jay62\kf_hollis_start.png",
      "v3_two_chars": r"D:\studio_media\comfyui\input\jay62\kf_both_start.png"}


def lab_to_srgb(lab):
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16) / 116
    fx, fz = fy + A / 500, fy - B / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    m = np.linalg.inv(np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                                [0.0193339, 0.1191920, 0.9503041]]))
    a = np.clip(xyz @ m.T, 0, 1)
    return np.clip(np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055), 0, 1)


def lab_of(img):
    return q.srgb_to_lab(np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0)


def fit(src_img, ref_img):
    s, r = lab_of(src_img).reshape(-1, 3), lab_of(ref_img).reshape(-1, 3)
    return s.mean(0), s.std(0) + 1e-6, r.mean(0), r.std(0)


def apply(img, t):
    ms, ss, mr, sr = t
    lab = (lab_of(img) - ms) / ss * sr + mr
    return Image.fromarray((lab_to_srgb(lab) * 255 + 0.5).astype(np.uint8))


def main():
    src, model, out_dir, out_jl = sys.argv[1:5]
    if len(sys.argv) > 5:  # optional: a different v3 start keyframe (JAY-9 11 Dec, LoRA keyframe kf_both_lora_s700306)
        KF["v3_two_chars"] = sys.argv[5]
    recs = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
    recs = [r for r in recs if r["model"] == model and r["test"] in KF]
    prof = {k: json.load(open(os.path.join(HERE, "profiles", f"{k}.json"), encoding="utf-8")) for k in ("hollis", "mosh")}
    emb = q.Embedder("cpu")
    R = {k: q.reference_embeddings(emb, p)[1] for k, p in prof.items()}
    clips = defaultdict(list)
    for r in recs:
        clips[(r["test"], r["seed"])].append(r)
    os.makedirs(out_dir, exist_ok=True)
    with open(out_jl, "w", encoding="utf-8") as fo:
        for (test, seed), rs in sorted(clips.items()):
            first = min(rs, key=lambda r: os.path.basename(r["image"]))["image"]
            t = fit(Image.open(first), Image.open(KF[test]))
            cache = {}
            for r in rs:
                if r["image"] not in cache:
                    cache[r["image"]] = apply(Image.open(r["image"]), t)
                    cache[r["image"]].save(os.path.join(out_dir, f"{test}__{os.path.basename(r['image'])}"))
                img = cache[r["image"]]
                x, y, w, h = r["bbox"]
                crop = img.crop((x, y, x + w, y + h))
                e = {k: v[0] for k, v in emb.embed([crop]).items()}
                c1, c3 = q.check1(crop, prof[r["lead"]]), q.check3(e, R[r["lead"]], prof[r["lead"]])
                o = {"image": r["image"], "test": test, "seed": seed, "lead": r["lead"], "bbox": r["bbox"],
                     "check1": c1["result"], "c1_dE76": c1.get("dE76"), "c1_dhue": c1.get("dhue"),
                     "check3": c3["result"], "c3_clip": c3["max_similarity"]["clip-vit-l-14-laion2b"],
                     "before": {k: r.get(k) for k in ("check1", "c1_dE76", "check3", "c3_clip")}}
                fo.write(json.dumps(o) + "\n")
                print(test, seed, r["lead"], os.path.basename(r["image"]), o["check1"], o["c1_dE76"], o["check3"], o["c3_clip"], flush=True)


if __name__ == "__main__":
    main()
