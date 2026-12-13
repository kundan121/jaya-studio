r"""Prop-presence check (JAY-9; asked by the Art Director and CEO on JAY-231, comments 7302a230 / c2e20224, 13 Dec 2026).
LTX can dissolve a held prop mid-shot (s620206: Hollis's notice whole at f56, sliver at f64, gone from f72) and the per-lead
checks don't see it. Same split as the cast and M-O2a checks: the vision model gives GEOMETRY ONLY (is the prop there,
and its box); code measures the box and decides.

Measured in code, inside the box (source-frame pixels):
  paper_px   pixels that look like the prop's paper: L* >= PAPER_L and chroma <= PAPER_C (off-white sheet)
  ink_frac   share of 'ink' pixels (L* <= INK_L) among the box pixels, a printed sheet has text, a white shirt has none
  edge_d     mean gradient magnitude on the paper pixels (text = high-frequency detail)
Adopted by the Art Director as a gating check (JAY-9 comment 4f0c10e1, 13 Dec 2026) for shots whose approved script has a
character holding or using a prop. Version and sha256 are recorded in questions\props.json (adoption_gate).
Verdict (thresholds PROVISIONAL: re-check on the first shot with a different prop and after 200 production frames):
  FAIL   the vision model reports no prop
  REVIEW the box holds almost no paper (< MIN_PAPER_PX: edge-on, shaded, or dissolving), too little to call it whole
         (< WHOLE_PAPER_PX), or paper with no print (ink_frac < MIN_INK: could be the shirt)
  PASS   otherwise
usage (library): prop_check.check(img, spec) with spec from shot config, e.g. PROPS['notice'].
CLI: python -I prop_check.py <image> [<image> ...] --prop notice  (prints one JSON line per image)
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlm  # noqa: E402

VERSION = "prop_check v1"
PROPS = {
    "notice": {"desc": "the sheet of paper (a printed notice) that the cat woman is holding",
               "holder": "the cat woman in the green cardigan"},
}
PAPER_L, PAPER_C, INK_L = 72.0, 20.0, 45.0
MIN_PAPER_PX, WHOLE_PAPER_PX, MIN_INK = 400, 2500, 0.01

PROP_BOX = {"type": "object", "properties": {
    "present": {"type": "boolean"},
    **{k: {"type": "integer", "minimum": 0, "maximum": 1000} for k in ("x0", "y0", "x1", "y1")}},
    "required": ["present", "x0", "y0", "x1", "y1"]}


def prop_box(img, spec):
    a, meta = vlm.ask(img, (f"Look for {spec['desc']}. Say whether that object is present in this image and give the tightest "
                            "box around the object itself on a 0-1000 scale (x0,y0 top-left, x1,y1 bottom-right). If it is "
                            "not present, answer present=false and give 0 for every coordinate. Do not box clothing, hands "
                            "or the background."), PROP_BOX)
    meta["prompt_version"] = "prop box v1"
    return a, meta


def _lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883], np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16; a = 500 * (f[..., 0] - f[..., 1]); b = 200 * (f[..., 1] - f[..., 2])
    return L, np.hypot(a, b)


def measure(img, box_px):
    x0, y0, x1, y1 = [int(round(v)) for v in box_px]
    rgb = np.asarray(img.convert("RGB"))[max(y0, 0):y1, max(x0, 0):x1]
    if rgb.size == 0:
        return {"paper_px": 0, "ink_frac": 0.0, "edge_d": 0.0, "box_px_area": 0}
    L, C = _lab(rgb)
    paper = (L >= PAPER_L) & (C <= PAPER_C)
    gy, gx = np.gradient(L)
    g = np.hypot(gx, gy)
    return {"paper_px": int(paper.sum()), "ink_frac": round(float((L <= INK_L).mean()), 4),
            "edge_d": round(float(g[paper].mean()) if paper.any() else 0.0, 2), "box_px_area": int(L.size)}


def verdict(present, m):
    if not present:
        return "FAIL", "vlm_not_present"
    if m["paper_px"] < MIN_PAPER_PX:  # v1 eval: real but edge-on or shaded sheets land here too -> eye check, never PASS
        return "REVIEW", "no_paper_in_box"
    if m["paper_px"] < WHOLE_PAPER_PX:
        return "REVIEW", "too_little_paper"
    if m["ink_frac"] < MIN_INK:
        return "REVIEW", "no_print"
    return "PASS", "ok"


CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions", "props.json")


def adoption_gate(verdict_):
    """Art Director JAY-9 4f0c10e1: the adopted version and sha256 live in questions\\props.json; if this file has changed
    since (sha mismatch) or the config is missing, a PASS is held as REVIEW. -> (verdict, sha, sha_adopted, note)"""
    import hashlib
    sha = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()
    try:
        cfg = json.load(open(CONFIG, encoding="utf-8"))["prop_check"]
    except (OSError, KeyError, ValueError):
        cfg = {}
    if sha != cfg.get("sha256") and verdict_ == "PASS":
        return "REVIEW", sha, cfg.get("sha256"), "prop_check.py changed since adoption (sha256 mismatch): PASS held as REVIEW"
    return verdict_, sha, cfg.get("sha256"), None


def check(img, spec):
    a, meta = prop_box(img, spec)
    W, H = img.size
    present = bool(a.get("present")) and a["x1"] > a["x0"] and a["y1"] > a["y0"]
    box = [a["x0"] * W / 1000, a["y0"] * H / 1000, a["x1"] * W / 1000, a["y1"] * H / 1000] if present else None
    m = measure(img, box) if present else {"paper_px": 0, "ink_frac": 0.0, "edge_d": 0.0, "box_px_area": 0}
    r, why = verdict(present, m)
    r, sha, sha_ad, note = adoption_gate(r)
    return {"result": r, "reason": why, "sha256": sha, "sha256_adopted": sha_ad, **({"note": note} if note else {}), "vlm_present": bool(a.get("present")), "box_px": [round(v, 1) for v in box] if box else None,
            **m, "version": VERSION, "thresholds": {"PAPER_L": PAPER_L, "PAPER_C": PAPER_C, "INK_L": INK_L, "MIN_PAPER_PX": MIN_PAPER_PX,
            "WHOLE_PAPER_PX": WHOLE_PAPER_PX, "MIN_INK": MIN_INK, "status": "PROVISIONAL"},
            "vlm": {"raw": meta.get("raw"), "model": meta.get("model"), "prompt_version": meta.get("prompt_version")}}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("images", nargs="+"); ap.add_argument("--prop", default="notice")
    a = ap.parse_args()
    for p in a.images:
        print(json.dumps({"image": p, **check(Image.open(p), PROPS[a.prop])}), flush=True)
