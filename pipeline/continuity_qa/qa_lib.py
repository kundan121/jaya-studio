r"""Continuity QA checks (JAY-9, plan 4.5, Bible section 8). Python: D:\studio_media\envs\comfy\python.exe -I.

Checks
  1 palette gate     key-light tone (median of the lightest third) of the gate garment vs the locked hex:
                     dE76 <= 8 and hue within +-6 deg. dE76 (plain Lab distance) is the metric the Art Director's
                     tools/palette_check.py v2 used when the thresholds were set.
  2 palette advisory same for the other regions, dE76 <= 12, advisory only.
  3 identity         max cosine similarity of the crop to the Bible references (turnaround + 16 expressions),
                     DINOv2-base CLS and CLIP ViT-L/14 image embeddings. Threshold from calibrate.py once approved.
  4 proportions      needs head and figure boxes from the vision model (not wired until that model is approved).
  5 outfit, 6 markings  yes/no checklists answered by a vision model (same).
A gating check that cannot run makes the frame INCOMPLETE. Only PASS on every gating check is a pass.
"""
import os

import numpy as np
from PIL import Image

MODELS = r"D:\studio_media\models\qa"
GATING = ("check1", "check3", "check4", "check5", "check6")


# ---------- colour ----------
def srgb_to_lab(rgb01):
    a = np.where(rgb01 <= 0.04045, rgb01 / 12.92, ((rgb01 + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def hex_rgb01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    ds = np.where(d == 0, 1, d)
    h = np.where(mx == r, ((g - b) / ds) % 6, np.where(mx == g, (b - r) / ds + 2, (r - g) / ds + 4)) * 60
    s = np.where(mx > 0, d / np.where(mx == 0, 1, mx), 0)
    return h, s, mx


def hue_deg(lab):
    return float(np.degrees(np.arctan2(lab[2], lab[1])) % 360)


def key_light(px):
    """median RGB of the lightest third (by L*) of the pixels"""
    L = srgb_to_lab(px)[:, 0]
    return np.median(px[L >= np.quantile(L, 2 / 3)], axis=0)


def to_hex(rgb01):
    return "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in rgb01)


def foreground(a, thr=8.0):
    """mask of pixels that differ from the border colour (for isolated characters on a plain background)"""
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = srgb_to_lab(np.median(border, axis=0))
    return np.linalg.norm(srgb_to_lab(a) - bg, axis=-1) > thr


def autocrop(img, pad=8):
    a = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    ys, xs = np.nonzero(foreground(a))
    if len(ys) == 0:
        return img
    return img.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, img.width), min(ys.max() + pad, img.height)))


def check1(crop, prof):
    g = prof["check1_palette_gate"]
    a = np.asarray(crop.convert("RGB"), dtype=np.float64) / 255.0
    h, s, v = hsv(a)
    m = (h >= g["mask_hsv"]["hue"][0]) & (h <= g["mask_hsv"]["hue"][1]) & (s >= g["mask_hsv"]["smin"]) & (v >= g["mask_hsv"]["vmin"])
    n = int(m.sum())
    if n < g["min_pixels"]:
        return {"result": "NOT_VISIBLE", "pixels": n, "note": f"{g['region']} not in frame enough to measure"}
    lit = key_light(a[m])
    ll, lr = srgb_to_lab(lit), srgb_to_lab(hex_rgb01(g["hex"]))
    dE = float(np.linalg.norm(ll - lr))
    dh = (hue_deg(ll) - hue_deg(lr) + 180) % 360 - 180
    ok = dE <= g["max_dE"] and abs(dh) <= g["max_hue_deg"]
    out = {"result": "PASS" if ok else "FAIL", "region": g["region"], "measured": to_hex(lit), "locked": g["hex"],
           "dE76": round(dE, 2), "dhue": round(float(dh), 2), "pixels": n}
    if not ok:
        out.update(shade_branch(lit, hex_rgb01(g["hex"]), ll, dh, g["max_hue_deg"]))
    return out


# Art Director, JAY-168 decision 1 (11 Dec 2026): a darker tone of the same paint is shade, not a recolour.
# Darken the locked colour in linear RGB to the measured luminance (same chromaticity), then dE76 against it.
SHADE_K_FLOOR, SHADE_MAX_DE = 0.30, 6.0
_Y = np.array([0.2126729, 0.7151522, 0.0721750])


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _enc(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)


def shade_branch(meas01, ref01, lab_meas, dhue, max_hue):
    """Only for tones darker than the lock; brighter (warm or coloured light) stays on the plain rule and fails."""
    k = float((_lin(meas01) @ _Y) / (_lin(ref01) @ _Y))
    if k >= 1:
        return {"shade": {"k": round(k, 3), "applied": False, "note": "brighter than the lock: no shade correction"}}
    dark = _enc(np.clip(_lin(ref01) * k, 0, 1))
    dEs = float(np.linalg.norm(lab_meas - srgb_to_lab(dark)))
    sh = {"k": round(k, 3), "dE_shade": round(dEs, 2), "dhue": round(float(dhue), 2), "shaded_lock": to_hex(dark), "applied": True}
    if k < SHADE_K_FLOOR:
        return {"result": "NOT_VISIBLE", "too_dark": True, "note": "too dark to judge colour", "shade": sh}
    if dEs <= SHADE_MAX_DE and abs(dhue) <= max_hue:
        return {"result": "PASS_SHADED", "shade": sh}
    return {"shade": sh}


def check2(crop, prof):
    c = prof["check2_palette_advisory"]
    a = np.asarray(crop.convert("RGB"), dtype=np.float64) / 255.0
    lab = srgb_to_lab(a)
    C = np.hypot(lab[..., 1], lab[..., 2])
    H = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    out = []
    for r in c["regions"]:
        m = (lab[..., 0] >= r["L"][0]) & (lab[..., 0] <= r["L"][1]) & (C >= r["C"][0]) & (C <= r["C"][1])
        if r["h"]:
            m &= (H >= r["h"][0]) & (H <= r["h"][1])
        n = int(m.sum())
        if n < c["min_pixels"]:
            out.append({"region": r["region"], "result": "NOT_VISIBLE", "pixels": n})
            continue
        lit = key_light(a[m])
        dE = float(np.linalg.norm(srgb_to_lab(lit) - srgb_to_lab(hex_rgb01(r["hex"]))))
        out.append({"region": r["region"], "result": "OK" if dE <= c["max_dE"] else "ADVISORY_FAIL",
                    "measured": to_hex(lit), "locked": r["hex"], "dE76": round(dE, 2), "pixels": n})
    return {"result": "ADVISORY", "regions": out}


# ---------- identity ----------
class Embedder:
    def __init__(self, device=None):
        import torch
        from transformers import AutoImageProcessor, AutoModel, CLIPModel, CLIPProcessor
        self.torch = torch
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        d = os.path.join(MODELS, "dinov2-base")
        c = os.path.join(MODELS, "clip-vit-l-14-laion2b")
        self.dp = AutoImageProcessor.from_pretrained(d, local_files_only=True)
        self.dm = AutoModel.from_pretrained(d, local_files_only=True).to(self.dev).eval()
        self.cp = CLIPProcessor.from_pretrained(c, local_files_only=True)
        self.cm = CLIPModel.from_pretrained(c, local_files_only=True).to(self.dev).eval()

    @staticmethod
    def square(img, fill=(128, 128, 128)):
        img = img.convert("RGB")
        s = max(img.size)
        bg = Image.new("RGB", (s, s), fill)
        bg.paste(img, ((s - img.width) // 2, (s - img.height) // 2))
        return bg

    def embed(self, imgs):
        t = self.torch
        imgs = [self.square(i) for i in imgs]
        with t.no_grad():
            x = self.dp(images=imgs, return_tensors="pt").to(self.dev)
            dv = self.dm(**x).last_hidden_state[:, 0]
            x = self.cp(images=imgs, return_tensors="pt").to(self.dev)
            cv = self.cm.get_image_features(pixel_values=x["pixel_values"])
            if not isinstance(cv, t.Tensor):  # newer transformers may return an output object
                cv = cv.pooler_output if getattr(cv, "pooler_output", None) is not None else cv[0]
        n = lambda v: t.nn.functional.normalize(v.float(), dim=-1).cpu().numpy()
        return {"dinov2-base": n(dv), "clip-vit-l-14-laion2b": n(cv)}


def reference_embeddings(emb, prof, crop=True):
    refs = prof["check3_identity"]["references"]
    imgs = [Image.open(r["file"]) for r in refs]
    if crop:
        imgs = [autocrop(i) for i in imgs]
    return [r["view"] for r in refs], emb.embed(imgs)


def check3(e_crop, ref_e, prof, exclude=None):
    """e_crop: dict model -> (D,) ; ref_e: dict model -> (N,D). exclude: index of a reference to leave out."""
    c3 = prof["check3_identity"]
    th = c3["threshold"]
    gate = c3.get("gate") or list(th)  # v1.0 (JAY-74): only CLIP gates; DINOv2 is info_only
    out, ok = {}, True
    for k, R in ref_e.items():
        sims = R @ e_crop[k]
        if exclude is not None:
            sims = np.delete(sims, exclude)
        best = float(sims.max())
        out[k] = round(best, 4)
        if k in gate:
            ok &= th.get(k) is not None and best >= th[k]
    missing = [k for k in gate if th.get(k) is None]
    res = "INCOMPLETE" if missing else ("PASS" if ok else "FAIL")
    return {"result": res, "max_similarity": out, "threshold": th,
            **({"note": "threshold not calibrated/approved yet"} if missing else {})}


# ---------- frames ----------
def sample_frames(path, every=8):
    """(frame index, PIL image) for every `every`-th frame of a video, or each image of a folder."""
    if os.path.isdir(path):
        fs = sorted(f for f in os.listdir(path) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
        for i, f in enumerate(fs):
            yield i, Image.open(os.path.join(path, f)).convert("RGB")
        return
    if path.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        yield 0, Image.open(path).convert("RGB")
        return
    import av
    with av.open(path) as c:
        for i, fr in enumerate(c.decode(video=0)):
            if i % every == 0:
                yield i, fr.to_image()


def frame_verdict(checks):
    res = {k: v["result"] for k, v in checks.items() if k in GATING}
    if any(r == "FAIL" for r in res.values()):
        return "FAIL"
    if any(r in ("INCOMPLETE", "NOT_RUN") for r in res.values()) or set(res) != set(GATING):
        return "INCOMPLETE"
    if any(r == "REVIEW" for r in res.values()):
        return "REVIEW"  # Art Director's contact-sheet review decides (JAY-53)
    return "PASS"  # PASS or NOT_VISIBLE on every gating check
