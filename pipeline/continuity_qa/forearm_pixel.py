r"""M-O2a measured pixel check (JAY-231, Art Director ruling 1859b8bb, 13 Dec 2026). ADOPTED as M-O2a 13 Dec 2026
(Art Director 41456648) with PROVISIONAL thresholds (TH_ADOPTED; recorded with this file's sha256 in questions\mosh.json,
M-O2a "pixel_check"). run_qa.py uses it in place of the vision-model answer. Rule (b): raised arm, no grey fur -> REVIEW.

Question it replaces: "Is grey forearm fur visible between the end of the sleeve and the dark paw?" (Mosh check 5, O2).
The vision model is blind on Mosh's sleeves and arms (see JAY-168), so it only gives GEOMETRY here: a box around each
visible arm part below the sleeve (forearm + paw). Everything else is measured and decided in code:

  1. In each box: sleeve pixels = the hoodie mask of check 1 (mustard HSV). Arm pixels = not sleeve, not hoodie-like
     chroma, darker than the light background (L* < ARM_L_MAX, chroma < ARM_C_MAX).
  2. Cuff/paw split along the arm: principal axis of the arm pixels, oriented so t = 0 is the end nearest the sleeve
     pixels (the cuff). t is normalised between the 2nd and 98th percentile. Forearm band = t in FOREARM_T,
     paw = t in PAW_T.
  3. Median Lab of each band. Compared with the Mosh Bible hexes (fur #967B6A, paw/dark #312421) and the lightness
     step L*(forearm) - L*(paw).
  4. Verdict in code. Any region that cannot be found -> REVIEW, never PASS.
"""
import numpy as np

import qa_lib as q

FUR_HEX, PAW_HEX = "#967B6A", "#312421"
ARM_L_MAX, ARM_C_MAX = 78.0, 22.0
ARM_HUE, ARM_C_NEUTRAL = (15.0, 90.0), 3.0
FOREARM_T, PAW_T = (0.08, 0.40), (0.62, 1.0)
MIN_PX = 40
MIN_ASPECT = 1.8  # forearm + paw is clearly longer than wide; a paw alone is not
MAX_FILL = 0.80
RAISE_MARGIN = 0.05  # paw centre must sit this fraction of the arm length above the forearm centre to count as raised
RAISE_MIN_STEP = -5.0  # below this the bands are swapped (cuff end misread), not a raised arm: rule (b) does not apply
VERSION = "forearm_pixel v3 (13 Dec 2026): (b) raised-arm REVIEW rule, paw-above-cuff gate, step >= -5 guard; step < -5 -> REVIEW"
# Adopted by the Art Director 13 Dec 2026 (JAY-231 comment 41456648) as M-O2a. PROVISIONAL: to be reviewed after 200
# more production frames. dE is shade-corrected (lighting-tolerant, as check 1).
TH_ADOPTED = {"min_step_L": 14.0, "fur_max_dE": 10.0, "paw_max_dE": 15.0, "dE": "shade", "raised_review": True,
              "status": "provisional (Art Director 41456648, review after 200 production frames)"}
# validation default: no thresholds -> every arm REVIEW (eval_forearm / summarise_forearm pass their own)
TH = {"min_step_L": None, "fur_max_dE": None, "paw_max_dE": None}

ARM_ITEM = {"type": "object", "properties": {
    "which": {"type": "string", "enum": ["left_in_image", "right_in_image"]},
    **{k: {"type": "integer", "minimum": 0, "maximum": 1000} for k in ("x0", "y0", "x1", "y1")}},
    "required": ["which", "x0", "y0", "x1", "y1"]}


def arm_boxes(crop, who="Mosh, a raccoon man in a mustard hoodie"):
    """Vision model gives geometry only. -> ([{which, x0..y1}], meta)"""
    import vlm
    schema = {"type": "object", "properties": {"arms": {"type": "array", "maxItems": 2, "items": ARM_ITEM}}, "required": ["arms"]}
    prompt = (f"This image shows {who}, an original cartoon character. For each of his arms where some of the arm below "
              f"the hoodie sleeve can be seen, give the tightest box around that lower arm: from the end of the sleeve "
              f"(the ribbed cuff) to the fingertips, including the hand. Include a little of the sleeve cuff. Leave out "
              f"arms that are completely hidden. Coordinates on a 0-1000 scale of this image (x0,y0 top-left, "
              f"x1,y1 bottom-right).")
    out, meta = vlm.ask(crop, prompt, schema)
    meta["prompt_version"] = "arm box v1"
    return list(out.get("arms") or []), meta


def _px_box(b, W, H, pad=0.03):
    x0 = max(0, int((b["x0"] / 1000 - pad) * W)); y0 = max(0, int((b["y0"] / 1000 - pad) * H))
    x1 = min(W, int((b["x1"] / 1000 + pad) * W)); y1 = min(H, int((b["y1"] / 1000 + pad) * H))
    return x0, y0, x1, y1


def _prune_wide_lines(arm, k=1.8):
    """A floor strip, skirting board or door shadow joined to a fingertip shows up as rows (for a hanging arm) or columns
    (for a level arm) much wider than the arm. Drop lines wider than k x the median line width, then keep the largest
    piece. -> (mask, number of lines dropped)"""
    from scipy import ndimage
    ys, xs = np.nonzero(arm)
    if len(ys) < 20:
        return arm, 0
    P = np.stack([xs, ys], 1).astype(np.float64)
    _, _, vt = np.linalg.svd(P - P.mean(0), full_matrices=False)
    axis = 1 if abs(vt[0][1]) >= abs(vt[0][0]) else 0  # 1: mostly vertical arm -> look at rows
    w = arm.sum(axis=1 if axis == 1 else 0)
    med = np.median(w[w > 0])
    bad = w > k * med
    if not bad.any():
        return arm, 0
    arm = arm.copy()
    if axis == 1:
        arm[bad, :] = False
    else:
        arm[:, bad] = False
    lbl, n = ndimage.label(arm)
    if n == 0:
        return arm, int(bad.sum())
    sizes = ndimage.sum(arm, lbl, np.arange(1, n + 1))
    return lbl == (1 + int(np.argmax(sizes))), int(bad.sum())


def measure_arm(crop, box, prof):
    """-> dict with band medians, or {'found': False, 'why': ...}"""
    W, H = crop.size
    x0, y0, x1, y1 = _px_box(box, W, H)
    if x1 - x0 < 6 or y1 - y0 < 6:
        return {"found": False, "why": "box too small", "box_px": [x0, y0, x1, y1]}
    a = np.asarray(crop.crop((x0, y0, x1, y1)).convert("RGB"), dtype=np.float64) / 255.0
    g = prof["check1_palette_gate"]["mask_hsv"]
    h, s, v = q.hsv(a)
    sleeve = (h >= g["hue"][0] - 10) & (h <= g["hue"][1]) & (s >= g["smin"] - 0.1) & (v >= g["vmin"] - 0.1)
    lab = q.srgb_to_lab(a)
    C = np.hypot(lab[..., 1], lab[..., 2])
    Hh = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    # fur and paws are warm greys (Lab hue ~45-65 deg); near-neutral pixels (C < ARM_C_NEUTRAL) count whatever the hue.
    # Keeps out cool or green-grey backgrounds (the hallway door is hue ~100).
    arm = (~sleeve) & (lab[..., 0] < ARM_L_MAX) & (C < ARM_C_MAX) & (((Hh >= ARM_HUE[0]) & (Hh <= ARM_HUE[1])) | (C < ARM_C_NEUTRAL))
    # one connected piece: the arm. Opening cuts thin bridges (to leg fur under the hem); the piece chosen is the one
    # with the most pixels inside the unpadded vision-model box, among pieces touching sleeve pixels when there are any
    from scipy import ndimage
    # arm pixels only inside the vision-model box plus a 1 % margin (the 3 % padding is for the sleeve only): floor and
    # skirting strips just below the box were bridging into the arm on the hallway frames (v2 eval)
    bx0, by0, bx1, by1 = _px_box(box, W, H, pad=0.01)
    inner = np.zeros_like(arm)
    inner[max(0, by0 - y0):by1 - y0, max(0, bx0 - x0):bx1 - x0] = True
    arm = ndimage.binary_opening(arm & inner, np.ones((5, 5)))
    lbl, n = ndimage.label(arm)
    out = {"box_px": [x0, y0, x1, y1], "sleeve_px": int(sleeve.sum()), "pieces": int(n)}
    if n == 0:
        return dict(out, found=False, why="no arm pixels")
    near_sleeve = ndimage.binary_dilation(sleeve, np.ones((5, 5)))
    ids = np.arange(1, n + 1)
    in_box = ndimage.sum(inner, lbl, ids)
    touch = ndimage.sum(near_sleeve, lbl, ids) > 0
    score = np.where(touch, in_box, -1) if touch.any() else in_box
    pick = int(np.argmax(score))
    arm = lbl == ids[pick]
    touches_sleeve = bool(touch[pick])
    arm, out["pruned_lines"] = _prune_wide_lines(arm)
    ys, xs = np.nonzero(arm)
    out["arm_px"] = int(len(ys))
    if len(ys) < 2 * MIN_PX:
        return dict(out, found=False, why="too few arm pixels")
    # leak guard: an arm piece that runs along the box border has merged with another body part (face, leg, body)
    border = np.zeros_like(arm)
    iy0, ix0 = max(0, by0 - y0), max(0, bx0 - x0); iy1, ix1 = min(arm.shape[0], by1 - y0), min(arm.shape[1], bx1 - x0)
    border[iy0:iy0 + 3, ix0:ix1] = border[iy1 - 3:iy1, ix0:ix1] = True
    border[iy0:iy1, ix0:ix0 + 3] = border[iy0:iy1, ix1 - 3:ix1] = True
    bh, bw = iy1 - iy0, ix1 - ix0
    out["border_frac"] = round(float((arm & border).sum() / (2 * 3 * (bh + bw))), 3)
    # v4 eval: a tight vision-model box makes a clean arm touch all four sides, so border contact is logged only.
    # A piece that fills most of the box is a merge (face, body, background), not a forearm and a paw.
    out["fill"] = round(float(len(ys) / max(1, bh * bw)), 3)
    if out["fill"] > MAX_FILL:
        return dict(out, found=False, why=f"arm piece fills {out['fill']} of the box, merged with another part")
    P = np.stack([xs, ys], 1).astype(np.float64)
    sy, sx = np.nonzero(sleeve)
    # principal axis of the arm piece; t = 0 at the end where the piece touches the sleeve (the cuff). The hoodie body
    # is mustard too, so only sleeve pixels in contact with the arm piece are used to find the cuff end.
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c, full_matrices=False)
    t = (P - c) @ vt[0]
    contact = ndimage.binary_dilation(arm, np.ones((5, 5))) & sleeve
    cy, cx = np.nonzero(contact)
    lo0, hi0 = np.percentile(t, [2, 98])
    tc = (np.stack([cx, cy], 1) - c) @ vt[0] if len(cy) else np.zeros(0)
    n_lo = int((tc <= lo0 + 0.2 * (hi0 - lo0)).sum()); n_hi = int((tc >= hi0 - 0.2 * (hi0 - lo0)).sum())
    out["cuff_contact"] = [n_lo, n_hi]
    if touches_sleeve and max(n_lo, n_hi) >= 5 and max(n_lo, n_hi) >= 1.5 * min(n_lo, n_hi):
        # the cuff wraps the whole end of the arm; a hem or the body touches only a side
        if n_hi > n_lo:
            t = -t
        out["cuff_from"] = "sleeve contact at one end"
    else:
        if vt[0][1] < 0:  # no sleeve contact: assume the cuff is the upper end
            t = -t
        out["cuff_from"] = "upper end (no sleeve contact)"
    lo, hi = np.percentile(t, [2, 98])
    if hi - lo < 4:
        return dict(out, found=False, why="arm too short")
    t = (t - lo) / (hi - lo)
    L = lab[ys, xs]
    width = len(ys) / (hi - lo)
    res = dict(out, length_px=round(float(hi - lo), 1), width_px=round(float(width), 1), aspect=round(float((hi - lo) / width), 2))
    if res["aspect"] < MIN_ASPECT:
        return dict(res, found=False, why=f"paw only: visible lower arm is {res['aspect']}x as long as wide (< {MIN_ASPECT}), forearm hidden")
    res["found"] = True
    for name, (t0, t1) in (("forearm", FOREARM_T), ("paw", PAW_T)):
        m = (t >= t0) & (t <= t1)
        if m.sum() < MIN_PX:
            return dict(res, found=False, why=f"too few {name} pixels ({int(m.sum())})")
        med = np.median(L[m], axis=0)
        res[name] = {"px": int(m.sum()), "lab": [round(float(x), 2) for x in med]}
    res["geometry"] = _geometry(crop, prof, xs + x0, ys + y0, t)
    # band masks for the debug overlay (pixel coordinates in the crop)
    res["_masks"] = {"forearm": (xs[(t >= FOREARM_T[0]) & (t <= FOREARM_T[1])] + x0, ys[(t >= FOREARM_T[0]) & (t <= FOREARM_T[1])] + y0),
                     "paw": (xs[(t >= PAW_T[0])] + x0, ys[(t >= PAW_T[0])] + y0)}
    return res


def _hem_y(crop, prof):
    """Lowest row of the hoodie (mustard mask of check 1 over the whole character crop): the 99th percentile of the
    mask's y, so a few stray mustard pixels lower down don't count. None if there is too little hoodie."""
    a = np.asarray(crop.convert("RGB"), dtype=np.float64) / 255.0
    g = prof["check1_palette_gate"]["mask_hsv"]
    h, s, v = q.hsv(a)
    m = (h >= g["hue"][0]) & (h <= g["hue"][1]) & (s >= g["smin"]) & (v >= g["vmin"])
    ys = np.nonzero(m)[0]
    return float(np.percentile(ys, 99)) if len(ys) >= 200 else None


def _geometry(crop, prof, X, Y, t):
    """Raised-or-bent test for the (b) rule (Art Director 41456648): code decides from pixel geometry only.
    paw_above_cuff: the paw band's centre is higher in the image than the forearm band's centre (arm raised, palms up).
    paw_above_hem: the paw band's centre is above the hoodie hem (logged only, see below)."""
    fm, pm = (t >= FOREARM_T[0]) & (t <= FOREARM_T[1]), t >= PAW_T[0]
    fy, py = float(np.mean(Y[fm])), float(np.mean(Y[pm]))
    length = float(np.hypot(np.ptp(X), np.ptp(Y))) or 1.0
    hem = _hem_y(crop, prof)
    g = {"forearm_cy": round(fy, 1), "paw_cy": round(py, 1), "hem_y": None if hem is None else round(hem, 1),
         "paw_above_cuff": bool(py < fy - RAISE_MARGIN * length),
         "paw_above_hem": None if hem is None else bool(py < hem)}
    # v6 eval: Mosh's hoodie is long and his arms short, so his paws hang ABOVE the hem even on the Bible front view
    # (turn_front paw y 665, hem y 709). paw_above_hem is true for hanging arms, so it is logged only; the gate is
    # paw_above_cuff.
    g["raised"] = g["paw_above_cuff"]
    return g


def _lab_hex(h):
    return q.srgb_to_lab(q.hex_rgb01(h))


def _shade_dE(lab_meas, hex_ref):
    """dE76 against the locked colour darkened (or lightened) in linear RGB to the measured luminance: the same idea as
    the check 1 shade branch (Art Director, JAY-168), so scene lighting does not count as a recolour."""
    L = lab_meas[0]
    Ym = ((L + 16) / 116) ** 3 if L > 8 else L / 903.3
    ref = q.hex_rgb01(hex_ref)
    k = Ym / float(q._lin(ref) @ q._Y)
    shaded = q._enc(np.clip(q._lin(ref) * k, 0, 1))
    return float(np.linalg.norm(lab_meas - q.srgb_to_lab(shaded))), k


def score_arm(m, th=TH):
    """Metrics and the per-arm verdict (code only)."""
    if not m.get("found"):
        return {"result": "REVIEW", "why": m.get("why")}
    lf, lp = np.array(m["forearm"]["lab"]), np.array(m["paw"]["lab"])
    fur, paw = _lab_hex(FUR_HEX), _lab_hex(PAW_HEX)
    met = {"L_forearm": round(float(lf[0]), 2), "L_paw": round(float(lp[0]), 2), "step_L": round(float(lf[0] - lp[0]), 2),
           "dE_fur": round(float(np.linalg.norm(lf - fur)), 2), "dE_paw": round(float(np.linalg.norm(lp - paw)), 2),
           "C_forearm": round(float(np.hypot(lf[1], lf[2])), 2), "hue_forearm": round(q.hue_deg(lf), 1)}
    dsf, kf = _shade_dE(lf, FUR_HEX); dsp, kp = _shade_dE(lp, PAW_HEX)
    met.update(dE_fur_shade=round(dsf, 2), k_fur=round(kf, 3), dE_paw_shade=round(dsp, 2), k_paw=round(kp, 3))
    if any(th.get(k) is None for k in ("min_step_L", "fur_max_dE", "paw_max_dE")):
        return dict(met, result="REVIEW", why="thresholds not set (validation)")
    fails = []
    use = th.get("dE", "shade")  # 'shade' (lighting-tolerant, as check 1) or 'plain'
    if met["step_L"] < th["min_step_L"]: fails.append("step_L")
    if met["dE_fur_shade" if use == "shade" else "dE_fur"] > th["fur_max_dE"]: fails.append("dE_fur")
    if met["dE_paw_shade" if use == "shade" else "dE_paw"] > th["paw_max_dE"]: fails.append("dE_paw")
    # (b) rule, Art Director 41456648: no grey fur in the forearm band (step fails, colours otherwise fine) on an arm
    # raised or bent (paw above the cuff or above the hoodie hem) -> REVIEW for the AD's eye check, not FAIL. On those
    # poses the sleeve can legitimately reach the wrist (Bible falling/sneaking/shrugging/lying).
    geo = m.get("geometry") or {}
    # Guard (v7 eval): a strongly negative step means the cuff end was misread (paw touching the hoodie pocket), so
    # the bands are swapped on a HANGING arm and "paw above cuff" is an artefact. Real raised arms read -0.1..+10.8.
    if fails == ["step_L"] and th.get("raised_review") and geo.get("raised") and met["step_L"] >= RAISE_MIN_STEP:
        return dict(met, result="REVIEW", fails=fails, why="raised or bent arm, no grey fur in the band (rule b)", geometry=geo)
    # Art Director JAY-9 4f0c10e1 (13 Dec 2026): step < -5 L* means the cuff end was misread, so both bands (and their dE)
    # are unreliable -> REVIEW, never PASS and never FAIL. No automatic band flip.
    if met["step_L"] < RAISE_MIN_STEP:
        return dict(met, result="REVIEW", fails=fails, why="cuff end unreliable (step < -5 L*)", geometry=geo)
    return dict(met, result="FAIL" if fails else "PASS", fails=fails)


def frame_result(arms):
    """M-O2a asks whether grey forearm fur shows between sleeve and paw: one arm that shows it is enough (the other is
    often foreshortened or behind the body). PASS when any measured arm passes; FAIL when arms were measured and none
    passes; REVIEW when no arm could be measured (never PASS)."""
    rs = [a["score"]["result"] for a in arms]
    if "PASS" in rs:
        return "PASS"
    if "FAIL" in rs:
        return "FAIL"
    return "REVIEW"


def check(crop, prof, th=TH):
    boxes, meta = arm_boxes(crop)
    arms = []
    for b in boxes:
        m = measure_arm(crop, b, prof)
        masks = m.pop("_masks", None)
        arms.append({"which": b.get("which"), "box": {k: b[k] for k in ("x0", "y0", "x1", "y1")}, "measure": m,
                     "score": score_arm(m, th), "_masks": masks})
    return {"result": frame_result(arms), "arms": arms, "vlm": {k: meta.get(k) for k in ("model", "options", "prompt_version", "raw")}}
