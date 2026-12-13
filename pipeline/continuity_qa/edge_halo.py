r"""Advisory "edge halo" measure (Art Director, JAY-168 decision 3, 11 Dec 2026). Not gating; logged per character.

halo_dL = mean L* of the band 2-4 px just outside the character mask  -  mean L* of the band 8-16 px out.
A light rim around a pasted-looking character gives a positive number. Extra diagnostic (not the Art Director's metric):
inner_dL = mean L* of the band 0-3 px just inside the mask  -  the same 8-16 px outer band, in case the matte counts a
light rim as part of the character. Each band also gets a per-side split (top/bottom/left/right of the mask box).
Mask: BiRefNet v1 (licence register: MIT, approved) on the character crop at source scale, largest component.
usage (musubi venv, it has timm for BiRefNet): D:\studio_media\envs\musubi\Scripts\python.exe -I edge_halo.py <image> <x,y,w,h> <label> [<image> <x,y,w,h> <label> ...]
       --out D:\studio_media\logs\continuity_qa\edge_halo.jsonl [--save-masks DIR]"""
import argparse
import json
import os
import sys
import time

import numpy as np
import torch
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402

BIREFNET = r"D:\studio_media\models\birefnet"


def load():
    from transformers import AutoModelForImageSegmentation
    return AutoModelForImageSegmentation.from_pretrained(BIREFNET, trust_remote_code=True, local_files_only=True).to("cuda").eval().half()


@torch.no_grad()
def matte(model, img):
    x = img.convert("RGB").resize((1024, 1024), Image.BICUBIC)
    t = torch.from_numpy(np.asarray(x).astype(np.float32) / 255.0).permute(2, 0, 1)
    t = (t - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor([0.229, 0.224, 0.225])[:, None, None]
    p = model(t[None].to("cuda").half())[-1].sigmoid()[0, 0].float().cpu().numpy()
    return np.asarray(Image.fromarray((p * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)) / 255.0


def bands(mask):
    out_d = ndimage.distance_transform_edt(~mask)
    in_d = ndimage.distance_transform_edt(mask)
    return {"near": (out_d > 2) & (out_d <= 4), "far": (out_d > 8) & (out_d <= 16), "inner": mask & (in_d <= 3)}


def rim_peak(L, mask, ok, step=4.0, thr=5.0):
    """Diagnostic added 11 Dec after the first run: the visible rim is 1-2 px and BiRefNet keeps it INSIDE the mask, so
    the 2-4 px outer band misses it. At each mask-edge pixel, compare L* there with L* `step` px inward and outward along
    the edge normal. A halo is a lightness peak: lighter than both sides. -> mean peak (L*) and share of edge > thr."""
    sd = ndimage.distance_transform_edt(~mask) - ndimage.distance_transform_edt(mask)  # + outside, - inside
    sd = ndimage.gaussian_filter(sd, 1.0)
    gy, gx = np.gradient(sd)
    nrm = np.hypot(gx, gy) + 1e-6
    edge = mask & ~ndimage.binary_erosion(mask) & ok
    ys, xs = np.nonzero(edge)
    if len(ys) < 50:
        return None
    ny, nx = gy[ys, xs] / nrm[ys, xs], gx[ys, xs] / nrm[ys, xs]
    Ls = ndimage.gaussian_filter(L, 0.7)
    at = lambda dy, dx: ndimage.map_coordinates(Ls, [ys + dy, xs + dx], order=1, mode="nearest")
    rim = np.maximum(at(0, 0), at(ny, nx))  # edge pixel and 1 px outward (the rim can sit on either side)
    peak = rim - np.maximum(at(-step * ny, -step * nx), at(step * ny, step * nx))
    return {"mean": round(float(np.clip(peak, 0, None).mean()), 2), "share_over_%g" % thr: round(float((peak > thr).mean()), 3),
            "edge_px": int(len(ys))}


def measure(model, img, box, pad=24):
    x, y, w, h = box
    W, H = img.size
    c = img.crop((max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad))).convert("RGB")
    a = matte(model, c) > 0.5
    lab, n = ndimage.label(a)
    if n == 0:
        return None, None
    a = lab == (np.argmax(ndimage.sum(a, lab, range(1, n + 1))) + 1)
    L = q.srgb_to_lab(np.asarray(c, dtype=np.float64) / 255.0)[..., 0]
    b = bands(a)
    edge_ok = np.ones_like(a)
    edge_ok[:16, :] = edge_ok[-16:, :] = False
    edge_ok[:, :16] = edge_ok[:, -16:] = False  # bands cut by the crop edge are not used
    ys, xs = np.nonzero(a)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    ang = np.degrees(np.arctan2(-(yy - cy) / max(1, np.ptp(ys)), (xx - cx) / max(1, np.ptp(xs)))) % 360
    sides = {"right": (ang < 45) | (ang >= 315), "top": (ang >= 45) & (ang < 135), "left": (ang >= 135) & (ang < 225),
             "bottom": (ang >= 225) & (ang < 315)}

    def m(sel):
        s = sel & edge_ok
        return float(L[s].mean()) if s.sum() > 20 else None

    res = {"halo_dL": None, "inner_dL": None, "rim_peak": rim_peak(L, a, edge_ok), "sides": {}}
    far = m(b["far"])
    if far is not None:
        res["halo_dL"] = round(m(b["near"]) - far, 2) if m(b["near"]) is not None else None
        res["inner_dL"] = round(m(b["inner"]) - far, 2) if m(b["inner"]) is not None else None
    for k, s in sides.items():
        f, nr, inn = m(b["far"] & s), m(b["near"] & s), m(b["inner"] & s)
        res["sides"][k] = {"halo_dL": None if f is None or nr is None else round(nr - f, 2),
                           "inner_dL": None if f is None or inn is None else round(inn - f, 2)}
    return res, (c, a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("items", nargs="+")
    ap.add_argument("--out", default=r"D:\studio_media\logs\continuity_qa\edge_halo.jsonl")
    ap.add_argument("--save-masks", default="")
    a = ap.parse_args()
    assert len(a.items) % 3 == 0, "items come in threes: image box label"
    model = load()
    if a.save_masks:
        os.makedirs(a.save_masks, exist_ok=True)
    with open(a.out, "a", encoding="utf-8") as f:
        for i in range(0, len(a.items), 3):
            p, box, label = a.items[i], tuple(map(int, a.items[i + 1].split(","))), a.items[i + 2]
            res, dbg = measure(model, Image.open(p), box)
            rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "image": p, "bbox": box, "label": label,
                   "advisory": True, "metric": "halo_dL = L*(2-4 px out) - L*(8-16 px out); inner_dL = L*(0-3 px in) - same", **(res or {"error": "no mask"})}
            f.write(json.dumps(rec) + "\n")
            print(json.dumps({k: rec.get(k) for k in ("label", "halo_dL", "inner_dL", "sides")}), flush=True)
            if a.save_masks and dbg:
                c, m = dbg
                ov = np.asarray(c).copy()
                ov[m] = (ov[m] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
                Image.fromarray(ov).save(os.path.join(a.save_masks, f"{label}.png"))
    del model
    torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
