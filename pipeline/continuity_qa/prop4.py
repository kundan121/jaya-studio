r"""Check 4, proportions, v2 (JAY-9, 7 Dec 2026). Called through vlm.check4().

Why v2: v1 (one whole-image landmark call) misread the shoulder edges by 2-7 % and let shrugging, carrying and
cheering poses through as "upright, near front", which then failed by 18-54 % (check4_eval_20261207_052950.json).

Steps
1. framing   vlm.landmarks() on the whole crop, unchanged: its 'upright' also feeds checks 5-6 (owner-accepted),
             so it must not change. Its landmarks are the coarse pass.
2. pose gate a separate booleans-only call. Check 4 applies only if the whole body is in frame, she or he stands on
             both feet, both arms hang down at the sides (not raised, not carrying, not crossing the body), the body
             faces the viewer, and nothing covers the body. Otherwise NOT_VISIBLE (skipped), as the Bible allows.
3. head      zoomed crop around the coarse head box: ear tip, chin, left and right cheek edge.
4. torso     zoomed crop from the chin down: outer shoulder points and the widest garment points.
All coordinates are 0-1000 in the image sent and are mapped back to crop pixels in code.
"""
import vlm

POSE = {
    "whole_body": "the whole character is inside the image, from the ear tips to the soles of both feet",
    "standing": "standing on both feet with the legs roughly straight (not sitting, crouching, kneeling, jumping, running, falling or lying)",
    "arms_down": "both arms hang down near the sides of the body (not raised, not bent up, not pointing, not shrugging, not holding or carrying anything, not crossing in front of the body)",
    "facing_viewer": "the chest and face are turned towards the viewer (not a three-quarter, side or back view)",
    "body_unblocked": "no object, prop or other character covers any part of the body",
}

HEAD = {
    "ear_tip_y": "the top of the highest ear tip",
    "chin_y": "the lowest point of the chin (the bottom of the face, not the neck or collar)",
    "head_left_x": "the left-most point of the face and cheek fur (not the ears)",
    "head_right_x": "the right-most point of the face and cheek fur (not the ears)",
}
TORSO = {
    "shoulder_left_x": "the outer edge of the left shoulder: the outer point of the rounded top of the left upper arm, on the outline of the garment",
    "shoulder_right_x": "the outer edge of the right shoulder: the outer point of the rounded top of the right upper arm, on the outline of the garment",
    "body_left_x": "the left-most point of the garment outline at its widest (sleeves included; not the hands, paws or tail)",
    "body_right_x": "the right-most point of the garment outline at its widest (sleeves included; not the hands, paws or tail)",
}


def _ask_points(img, who, spec, what):
    schema = {"type": "object", "properties": {k: {"type": "integer", "minimum": 0, "maximum": 1000} for k in spec},
              "required": list(spec)}
    lm = "\n".join(f"- {k}: {v}" for k, v in spec.items())
    prompt = (f"This image is a close-up of {what} of {who}, an original cartoon character. Give these positions as "
              f"coordinates on a 0-1000 scale, where x=0 is the left edge and x=1000 the right edge of THIS image, y=0 "
              f"the top edge and y=1000 the bottom edge. Left and right mean left and right in the image. Be as precise "
              f"as you can.\n{lm}")
    return vlm.ask(img, prompt, schema)


def pose_gate(img, who):
    schema = {"type": "object", "properties": {k: {"type": "boolean"} for k in POSE}, "required": list(POSE)}
    lines = "\n".join(f"- {k}: {v}" for k, v in POSE.items())
    prompt = (f"This image shows {who}, an original cartoon character. Answer true or false for each statement, "
              f"strictly from what is visible.\n{lines}")
    out, meta = vlm.ask(img, prompt, schema)
    meta["prompt_version"] = "pose gate v1"
    return {k: bool(out.get(k)) for k in POSE}, meta


def _box(cx0, cy0, cx1, cy1, size):
    w, h = size
    return (max(0, int(cx0)), max(0, int(cy0)), min(w, int(cx1)), min(h, int(cy1)))


def measure(img, who, coarse):
    """coarse: landmarks() output (0-1000 of img). -> (pixel landmarks dict, metas)"""
    w, h = img.size
    px = {k: coarse[k] * (w if k.endswith("_x") else h) / 1000 for k in vlm.LANDMARKS}
    fig = px["sole_y"] - px["ear_tip_y"]
    hh = max(px["chin_y"] - px["ear_tip_y"], 0.05 * fig)
    hw = max(px["head_right_x"] - px["head_left_x"], 0.05 * fig)
    metas = {}
    # head crop: generous margins so a wrong coarse box still contains the head
    hb = _box(px["head_left_x"] - 0.35 * hw, px["ear_tip_y"] - 0.25 * hh, px["head_right_x"] + 0.35 * hw,
              px["chin_y"] + 0.35 * hh, img.size)
    p, metas["head"] = _ask_points(img.crop(hb), who, HEAD, "the head")
    out = dict(px)
    for k in HEAD:
        o, span = (hb[0], hb[2] - hb[0]) if k.endswith("_x") else (hb[1], hb[3] - hb[1])
        out[k] = o + p[k] * span / 1000
    # torso crop: full width of the character crop (a coarse body box can cut off a sleeve), chin to ~60 % of figure
    tb = _box(0, out["chin_y"] - 0.05 * fig, w, out["chin_y"] + 0.55 * fig, img.size)
    body = {k: v for k, v in TORSO.items() if k.startswith("body_")}
    p, metas["torso"] = _ask_points(img.crop(tb), who, body, "the upper body and arms")
    for k in body:
        out[k] = tb[0] + p[k] * (tb[2] - tb[0]) / 1000
    # shoulder band: full width, from the chin down to ~20 % of the figure, so the model sees only the shoulders
    sb = _box(0, out["chin_y"] - 0.03 * fig, w, out["chin_y"] + 0.2 * fig, img.size)
    sh = {k: v for k, v in TORSO.items() if k.startswith("shoulder_")}
    p, metas["shoulders"] = _ask_points(img.crop(sb), who, sh, "the shoulders")
    for k in sh:
        out[k] = sb[0] + p[k] * (sb[2] - sb[0]) / 1000
    metas["boxes"] = {"head": hb, "torso": tb, "shoulders": sb}
    return out, metas


def ratios_px(p):
    fig = p["sole_y"] - p["ear_tip_y"]
    head_h = p["chin_y"] - p["ear_tip_y"]
    head_w = p["head_right_x"] - p["head_left_x"]
    if min(fig, head_h, head_w) <= 0:
        return None
    return {"heads_tall": fig / head_h,
            "body_width_over_figure": (p["body_right_x"] - p["body_left_x"]) / fig,
            "shoulder_width_over_head_width": (p["shoulder_right_x"] - p["shoulder_left_x"]) / head_w}


def check4(img, who, prof):
    coarse, fmeta = vlm.landmarks(img, who)
    res = {"framing": coarse, "vlm": fmeta, "version": "check4 v2"}
    gate, gmeta = pose_gate(img, who)
    res.update(pose_gate=gate, pose_gate_vlm=gmeta)
    failed = [f"{k}=False" for k in ("full_body", "upright", "near_front") if not coarse.get(k)]
    failed += [f"{k}=False" for k, v in gate.items() if not v]
    if failed:
        # Art Director, JAY-61: logged as SKIPPED with the failed gate field, never as a pass
        return dict(res, result="SKIPPED", skipped_because=failed,
                    note="no proportion check: not a full-body, standing, arms-down, front-facing frame")
    p, metas = measure(img, who, coarse)
    r = ratios_px(p)
    if r is None:
        return dict(res, result="INCOMPLETE", note="landmarks inconsistent", landmarks_px=p, measure_vlm=metas)
    c = prof["check4_proportions"]
    dev = {k: round(r[k] / t - 1, 4) for k, t in c["targets"].items()}
    gates = c.get("gate") or list(c["targets"])  # profiles before JAY-61 gate every ratio
    ok = all(abs(dev[k]) <= c["tolerance"] for k in gates)
    adv = {k: {"deviation": dev[k], "flag": "review" if abs(dev[k]) > a["review_beyond"] else "ok"}
           for k, a in (c.get("advisory") or {}).items() if k in dev}
    return dict(res, result="PASS" if ok else "FAIL", gated=gates, ratios={k: round(v, 4) for k, v in r.items()},
                deviation=dev, advisory=adv, landmarks_px={k: round(v, 1) for k, v in p.items()}, measure_vlm=metas)
