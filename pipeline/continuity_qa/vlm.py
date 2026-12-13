r"""Vision-model client for Continuity QA checks 4-6 (JAY-9). Talks to the local Ollama server (127.0.0.1:11434),
model qwen4:latest (owner's choice, 6 Dec 2026; licence row in licence_register.csv). Standard library only.

Every call uses temperature 0 and a fixed seed, and the model name, digest, prompt and raw answer are returned so
the shot report can log them (seed-and-settings rule).
"""
import base64
import io
import json
import urllib.request

URL = "http://127.0.0.1:11434"
MODEL = "qwen4:latest"
OPTIONS = {"temperature": 0, "seed": 1, "top_k": 1, "num_ctx": 8192}
# JAY-66: Ollama frees the model this long after the last call (default would be 5 min). Long enough to stay loaded
# between the calls of a batch; batch drivers unload at the end with pipeline\gpu_release.py (released(ollama=True)).
KEEP_ALIVE = "60s"


def unload():
    """Unload MODEL from the GPUs now (keep_alive 0). Takes effect once in-flight requests finish."""
    body = {"model": MODEL, "keep_alive": 0}
    req = urllib.request.Request(URL + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=60).read()


def _b64(img, max_side=1024):
    img = img.convert("RGB")
    s = max(img.size)
    if s > max_side:
        img = img.resize((round(img.width * max_side / s), round(img.height * max_side / s)))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def model_digest():
    tags = json.load(urllib.request.urlopen(URL + "/api/tags", timeout=30))
    return next((m["digest"] for m in tags["models"] if m["name"] == MODEL), None)


def ask(img, prompt, schema, think=False, timeout=600):
    body = {"model": MODEL, "stream": False, "think": think, "format": schema, "options": OPTIONS,
            "keep_alive": KEEP_ALIVE, "messages": [{"role": "user", "content": prompt, "images": [_b64(img)]}]}
    req = urllib.request.Request(URL + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=timeout))
    raw = r["message"]["content"]
    return json.loads(raw), {"model": MODEL, "options": OPTIONS, "think": think, "raw": raw,
                             "eval_s": round(r.get("total_duration", 0) / 1e9, 1)}


LANDMARKS = {
    "ear_tip_y": "top of the highest ear tip",
    "chin_y": "bottom of the chin",
    "sole_y": "bottom of the lowest foot (sole)",
    "head_left_x": "left edge of the head (outer cheek fur, not the ears)",
    "head_right_x": "right edge of the head (outer cheek fur, not the ears)",
    "shoulder_left_x": "left edge of the garment at shoulder height",
    "shoulder_right_x": "right edge of the garment at shoulder height",
    "body_left_x": "left-most point of the garment at its widest (sleeves included, not the hands or tail)",
    "body_right_x": "right-most point of the garment at its widest (sleeves included, not the hands or tail)",
}


def landmarks(img, who, think=False):
    """-> ({framing fields, landmark coordinates in 0-1000 image-relative units}, meta)"""
    props = {"full_body": {"type": "boolean"}, "upright": {"type": "boolean"}, "near_front": {"type": "boolean"}}
    props.update({k: {"type": "integer", "minimum": 0, "maximum": 1000} for k in LANDMARKS})
    schema = {"type": "object", "properties": props, "required": list(props)}
    lm = "\n".join(f"- {k}: {v}" for k, v in LANDMARKS.items())
    prompt = (f"This image shows {who}, an original cartoon character. First say whether the whole body from ear tips to feet "
              f"is in frame (full_body), whether the character stands roughly upright (upright: false for falling, lying, "
              f"crouching or jumping), and whether the body faces the viewer within about 30 degrees (near_front).\n"
              f"Then give these positions as coordinates on a 0-1000 scale, where x=0 is the left edge and x=1000 the right "
              f"edge of the image, y=0 the top edge and y=1000 the bottom edge. Be as precise as you can.\n{lm}")
    return ask(img, prompt, schema, think)


def ratios(p, size):
    """landmarks (0-1000) + image (w, h) -> the three gated ratios of Bible section 3"""
    w, h = size
    fig = (p["sole_y"] - p["ear_tip_y"]) * h / 1000
    head_h = (p["chin_y"] - p["ear_tip_y"]) * h / 1000
    head_w = (p["head_right_x"] - p["head_left_x"]) * w / 1000
    sh = (p["shoulder_right_x"] - p["shoulder_left_x"]) * w / 1000
    body = (p["body_right_x"] - p["body_left_x"]) * w / 1000
    if min(fig, head_h, head_w) <= 0:
        return None
    return {"heads_tall": fig / head_h, "body_width_over_figure": body / fig, "shoulder_width_over_head_width": sh / head_w}


def check4(img, who, prof, think=False):
    """Check 4 v2 (prop4.py): pose gate + zoomed head and torso passes. Returns 'framing' (this module's
    landmarks() output, unchanged) so run_qa.py can still read 'upright' for checks 5-6."""
    import prop4
    return prop4.check4(img, who, prof)


def check4_v1(img, who, prof, think=False):
    """v1, kept for comparison: one whole-image landmark call (check4_eval_20261207_052950.json)."""
    p, meta = landmarks(img, who, think)
    c = prof["check4_proportions"]
    if not (p["full_body"] and p["upright"] and p["near_front"]):
        return {"result": "NOT_VISIBLE", "note": "skipped: not a full-body, upright, near-front frame", "framing": p, "vlm": meta}
    r = ratios(p, img.size)
    if r is None:
        return {"result": "INCOMPLETE", "note": "landmarks inconsistent", "landmarks": p, "vlm": meta}
    dev = {k: round(r[k] / t - 1, 4) for k, t in c["targets"].items()}
    ok = all(abs(d) <= c["tolerance"] for d in dev.values())
    return {"result": "PASS" if ok else "FAIL", "ratios": {k: round(v, 4) for k, v in r.items()}, "deviation": dev,
            "landmarks": p, "vlm": meta}


def checklist(img, who, items, think=False):
    """-> list of {item, answer: yes|no|not_visible, why}"""
    n = len(items)
    schema = {"type": "object", "properties": {"answers": {"type": "array", "minItems": n, "maxItems": n, "items": {
        "type": "object", "properties": {"n": {"type": "integer"}, "answer": {"type": "string", "enum": ["yes", "no", "not_visible"]},
                                          "why": {"type": "string"}}, "required": ["n", "answer", "why"]}}},
              "required": ["answers"]}
    qs = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(items))
    prompt = (f"This image shows {who}, an original cartoon character. Look closely at the image and answer each question "
              f"strictly from what is visible. Answer 'yes', 'no', or 'not_visible' (only when the part asked about is not in "
              f"the frame or is fully hidden). Give a short reason for each answer.\n\n{qs}")
    # Prompt v1. A v2 with extra rules (judge only visible details, lenient finger counting) was tested on
    # 7 Dec 2026 and made false fails worse (Hollis cardigan 5 -> 17, hands 1 -> 15); see vlm_eval_console2.txt.
    out, meta = ask(img, prompt, schema, think)
    ans = sorted(out["answers"], key=lambda a: a["n"])
    return [{"item": items[i], "answer": a["answer"], "why": a["why"]} for i, a in enumerate(ans[:n])], meta


# --- One-detail questions (JAY-53, questions\<lead>.json) -------------------------------------------------------------

def load_questions(lead):
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions", f"{lead}.json")
    return json.load(open(p, encoding="utf-8"))


def questions(img, who, qs, think=False, frame_step=False):
    """Ask one-detail questions (list of dicts from questions\\<lead>.json). Each answer is yes|no|not_visible,
    a count question gets a number (as text) or not_visible, and not_visible is offered only where the question
    names a 'not visible when' condition. frame_step (prompt v2, under test): for questions with a condition the
    model first says whether the detail is in frame ('in_frame'); 'no' there makes the answer not_visible in code.
    -> ({id: {answer, why[, in_frame]}}, meta)"""
    if frame_step:
        return _questions_frame_step(img, who, qs, think)
    props, lines = {}, []
    for i, x in enumerate(qs):
        if x.get("type") == "count":
            enum = [str(k) for k in range(0, 13)] + ["not_visible"]
            hint = "Answer with a number"
        else:
            enum = ["yes", "no"] + (["not_visible"] if x.get("nv") else [])
            hint = "Answer yes or no"
        hint += f"; answer not_visible only when {x['nv']}." if x.get("nv") else " (never not_visible)."
        props[x["id"]] = {"type": "object", "properties": {"why": {"type": "string"}, "answer": {"type": "string", "enum": enum}},
                          "required": ["why", "answer"]}
        lines.append(f"{i + 1}. [{x['id']}] {x['q']} ({hint})")
    schema = {"type": "object", "properties": props, "required": list(props)}
    prompt = (f"This image shows {who}, an original cartoon character. Look closely at the image and answer each question "
              f"strictly from what is visible. Each question asks about one detail only. A detail that is in frame but "
              f"looks wrong is 'no', never 'not_visible'. Give a short reason, then the answer.\n\n" + "\n".join(lines))
    out, meta = ask(img, prompt, schema, think)
    meta["prompt_version"] = "one-detail v1"
    return {k: {"answer": str(v["answer"]), "why": v["why"]} for k, v in out.items() if k in props}, meta


def _questions_frame_step(img, who, qs, think=False):
    props, lines = {}, []
    for i, x in enumerate(qs):
        enum = ([str(k) for k in range(0, 13)] if x.get("type") == "count" else ["yes", "no"])
        p = {"why": {"type": "string"}}
        if x.get("nv"):
            p["in_frame"] = {"type": "string", "enum": ["yes", "no"]}
            lines.append(f"{i + 1}. [{x['id']}] First, in_frame: is the detail asked about in frame and not hidden? "
                         f"It counts as not in frame when {x['nv']}. Then: {x['q']}")
        else:
            lines.append(f"{i + 1}. [{x['id']}] {x['q']}")
        p["answer"] = {"type": "string", "enum": enum}
        props[x["id"]] = {"type": "object", "properties": p, "required": list(p)}
    schema = {"type": "object", "properties": props, "required": list(props)}
    prompt = (f"This image shows {who}, an original cartoon character. Look closely at the image and answer each question "
              f"strictly from what is visible. Each question asks about one detail only. Many images are close-ups: check "
              f"whether the detail is actually inside the image before judging it. If the detail is in frame but looks "
              f"wrong, in_frame is yes and the answer is no. Give a short reason first.\n\n" + "\n".join(lines))
    out, meta = ask(img, prompt, schema, think)
    meta["prompt_version"] = "one-detail v2 (frame step)"
    res = {}
    for k, v in out.items():
        if k not in props:
            continue
        a = "not_visible" if v.get("in_frame") == "no" else str(v["answer"])
        res[k] = {"answer": a, "why": v["why"], "in_frame": v.get("in_frame"), "raw_answer": str(v["answer"])}
    return res, meta


REGIONS = {
    "belly": "the belly / lower front of the torso (where a hoodie pocket or a cardigan hem sits)",
    "forearms": "at least one forearm (between elbow and wrist)",
    "hands": "at least one hand",
    "legs": "at least one leg (thigh, knee or shin)",
    "feet": "at least one foot",
    "tail": "any part of the tail",
    "tail_whole": "the WHOLE tail, from where it leaves the body to its end, with no part cut off by the image edge "
                  "or hidden behind the body, a leg or an object",
}


def regions(img, who, think=False):
    """Framing step, region part (JAY-53): which body regions are inside the image. -> ({region: bool}, meta).
    Used only to turn an answer into not_visible when the region it asks about is out of frame (apply_framing)."""
    schema = {"type": "object", "properties": {k: {"type": "boolean"} for k in REGIONS}, "required": list(REGIONS)}
    lines = "\n".join(f"- {k}: {v}" for k, v in REGIONS.items())
    prompt = (f"This image shows {who}, an original cartoon character. For each body part below, say whether it is "
              f"inside the image (true) or not (false). A part cut off by the image edge, for example below the bottom "
              f"of a head-and-shoulders close-up, is false. Judge only whether the part is in the picture, not whether "
              f"it looks right.\n{lines}")
    out, meta = ask(img, prompt, schema, think)
    meta["prompt_version"] = "regions v1"
    return {k: bool(out.get(k)) for k in REGIONS}, meta


def apply_framing(qs, ans, reg):
    """Code overrides from the framing step (Art Director's conditions, JAY-53 comment f5f7d394):
    - frame_regions: the answer becomes not_visible ONLY when the framing step says every listed region is out of
      frame. A region in frame never changes an answer.
    - no_if_region_false (condition questions 'whole tail visible?'): the answer becomes 'no' when the framing step
      says that region (tail_whole) is not wholly visible, so the tail count does not apply.
    The model's raw answer is kept next to every override (raw_answer, override). Returns a new dict."""
    out = {k: dict(v) for k, v in ans.items()}
    for x in qs:
        a = out.get(x["id"])
        if a is None or reg is None:
            continue
        rs = x.get("frame_regions")
        if rs and a["answer"] != "not_visible" and all(reg.get(r) is False for r in rs):
            a.update(raw_answer=a["answer"], answer="not_visible", override="framing: " + ", ".join(rs) + " out of frame")
        c = x.get("no_if_region_false")
        if c and a["answer"] == "yes" and reg.get(c) is False:
            a.update(raw_answer=a["answer"], answer="no", override=f"framing: {c} false")
    return out


PART_BOX = {"type": "object", "properties": {"present": {"type": "boolean"}, **{k: {"type": "integer", "minimum": 0, "maximum": 1000}
            for k in ("x0", "y0", "x1", "y1")}}, "required": ["present", "x0", "y0", "x1", "y1"]}
PART_DESC = {"tail": "the whole TAIL only (from where it leaves the body to its end)"}


def part_box(img, who, part, edge=10):
    """Box around one body part, from the vision model; size and cut-off decided in code (Art Director, JAY-168).
    The crop is at source-frame scale, so the long side is in source-frame pixels. A box edge within `edge` of the
    0-1000 crop border counts as cut off by the crop. -> ({present, long_px, touches_edge, box_px}, meta)"""
    a, meta = ask(img, f"This image shows {who}, an original cartoon character. Give the tightest box around "
                       f"{PART_DESC[part]}, on a 0-1000 scale (x0,y0 top-left, x1,y1 bottom-right). Say whether it is present.",
                  PART_BOX)
    meta["prompt_version"] = "part box v1"
    if not a.get("present"):
        return {"present": False, "long_px": 0, "touches_edge": None, "raw": a}, meta
    W, H = img.size
    box = (a["x0"] * W / 1000, a["y0"] * H / 1000, a["x1"] * W / 1000, a["y1"] * H / 1000)
    touches = min(a["x0"], a["y0"]) <= edge or max(a["x1"], a["y1"]) >= 1000 - edge
    return {"present": True, "long_px": round(max(box[2] - box[0], box[3] - box[1]), 1), "touches_edge": bool(touches),
            "box_px": [round(v, 1) for v in box], "raw": a}, meta


CAST_ITEM = {"type": "object", "properties": {
    "description": {"type": "string"}, "wears_clothes": {"type": "boolean"},
    **{k: {"type": "integer", "minimum": 0, "maximum": 1000} for k in ("x0", "y0", "x1", "y1")}},
    "required": ["description", "wears_clothes", "x0", "y0", "x1", "y1"]}


def cast_list(img):
    """'No extra characters' check (JAY-231, Art Director comment 34113ba3 decision 3). The vision model only LISTS
    the animal or animal-like characters it sees; the count and the pass/fail are decided in code (cast_verdict).
    -> ([{description, wears_clothes, x0..y1}], meta)"""
    schema = {"type": "object", "properties": {"characters": {"type": "array", "items": CAST_ITEM}}, "required": ["characters"]}
    prompt = ("List every character in this image that is an animal or an animal-like cartoon character, one entry per "
              "individual creature. Include small ones, ones in the background, ones partly hidden and ones partly cut off "
              "by the image edge. A tail belongs to the creature it is attached to; a creature with its own head counts "
              "as a separate entry. Do not list shadows, reflections, or pictures printed on paper or walls. For each, "
              "give a short description, whether it wears clothes, and its box on a 0-1000 scale (x0,y0 top-left, "
              "x1,y1 bottom-right).")
    out, meta = ask(img, prompt, schema)
    meta["prompt_version"] = "cast list v1"
    return list(out.get("characters") or []), meta


CAST_TILE_ITEM = {"type": "object", "properties": {
    "description": {"type": "string"}, "head_visible": {"type": "boolean"}, "wears_clothes": {"type": "boolean"}},
    "required": ["description", "head_visible", "wears_clothes"]}


def floor_tiles(img):
    """Zoom pass for cast_check (JAY-231 eval v2: whole-frame cast_list missed the small extra raccoon on s620201 f32 at
    the 1024 px downscale). Bottom half of the frame, two overlapping tiles of <= 1024 px wide (native resolution)."""
    W, H = img.size
    tw = min(W, max(W // 2 + W // 10, 1)); y0 = H // 2
    return [img.crop((0, y0, tw, H)), img.crop((W - tw, y0, W, H))]


def cast_tile(tile):
    """-> ([{description, head_visible, wears_clothes}], meta) for one floor tile."""
    schema = {"type": "object", "properties": {"characters": {"type": "array", "items": CAST_TILE_ITEM}}, "required": ["characters"]}
    prompt = ("This is the lower part of a cartoon frame. List every animal or animal-like character or body part of one "
              "that you can see, one entry per individual creature. A tail, legs or feet belong to the creature they are "
              "attached to. For each, give a short description, whether that creature's own head (face) is inside this "
              "image, and whether it wears clothes.")
    out, meta = ask(tile, prompt, schema)
    meta["prompt_version"] = "cast tile v1"
    return list(out.get("characters") or []), meta


def cast_check(img, expected, cast_clothed=True):
    """Whole-frame cast_list + floor-tile zoom pass; all pass/fail in code. Tile rule 'floor_unclothed_head': a creature
    with its own head in a floor tile and no clothes (cast members always wear clothes). -> (verdict, raw)"""
    chars, m0 = cast_list(img)
    v = cast_verdict(chars, expected, cast_clothed)
    tiles = []
    for t in floor_tiles(img):
        tc, _ = cast_tile(t); tiles.append(tc)
    if cast_clothed and any(c.get("head_visible") and not c.get("wears_clothes") for tc in tiles for c in tc):
        v["rules"].append("floor_unclothed_head"); v["result"] = "FAIL"
    return v, {"characters": chars, "tiles": tiles, "vlm": {k: m0.get(k) for k in ("model", "options", "prompt_version")}}


def cast_verdict(chars, expected, cast_clothed=True):
    """Pass rules in code. FAIL when more creatures are listed than the shot's cast (rule 'count'), or, for a cast whose
    members all wear clothes (Hollis, Mosh), when any listed creature wears none (rule 'unclothed': catches an extra
    animal in a frame where a lead has left). Fewer creatures than the cast is logged, not failed here (the per-lead
    bounding box already reports CHARACTER_MISSING). -> {result, count, expected, rules: [...]}"""
    n = len(chars)
    rules = (["count"] if n > expected else []) + (["unclothed"] if cast_clothed and any(not c.get("wears_clothes") for c in chars) else [])
    return {"result": "FAIL" if rules else "PASS", "count": n, "expected": expected, "rules": rules, "fewer": n < expected}


def size_gate(qs, crop, who):
    """For questions with min_px (JAY-168 decision 2): {id: info}, gating=True only when the part is whole (box not
    cut off by the crop edge) and its long side is >= min_px. The condition question (only_if) still has to be yes."""
    need = [x for x in qs if x.get("min_px")]
    if not need:
        return {}, None
    boxes, metas = {}, {}
    for part in {x["size_part"] for x in need}:
        boxes[part], metas[part] = part_box(crop, who, part)
    out = {}
    for x in need:
        b = boxes[x["size_part"]]
        out[x["id"]] = dict(b, min_px=x["min_px"], gating=bool(b["present"] and not b["touches_edge"] and b["long_px"] >= x["min_px"]))
    return out, metas


def score(qs, ans, upright=None, sizes=None):
    """Pass rules in code. -> (result, per-item {item: result}, per-question {id: verdict}).
    verdict: pass | fail | not_visible | review | skipped (condition question or only_if not met).
    An item passes when every question is yes or not_visible; count ranges are applied here; a question with
    only_if counts only when its condition question is 'yes'. review_if_not_upright: a 'no' in a frame the
    framing step calls not upright goes to the Art Director's contact-sheet review (neither pass nor fail).
    result: FAIL if any item fails, else REVIEW if any needs review, else NOT_VISIBLE if nothing was visible, else PASS."""
    per_q = {}
    for x in qs:
        a = ans.get(x["id"], {}).get("answer")
        if a is None:
            per_q[x["id"]] = "missing"
            continue
        if x.get("role") == "condition":
            per_q[x["id"]] = "skipped"
            continue
        if x.get("only_if") and ans.get(x["only_if"], {}).get("answer") != "yes":
            per_q[x["id"]] = "skipped"
            continue
        if a == "not_visible":
            per_q[x["id"]] = "not_visible"
        elif a == "review":  # set by a code check (M-O2a pixel check, JAY-231): Art Director eye check, never a pass
            per_q[x["id"]] = "review"
        elif x.get("min_px") and not (sizes or {}).get(x["id"], {}).get("gating"):
            per_q[x["id"]] = "not_measurable"  # JAY-168: count gates only on a whole tail >= min_px; no fail, no review
        elif x.get("type") == "count":
            lo, hi = x["range"]
            per_q[x["id"]] = "pass" if lo <= int(a) <= hi else "fail"
        elif a == "yes":
            per_q[x["id"]] = "pass"
        elif x.get("review_if_not_upright") and upright is False:
            per_q[x["id"]] = "review"
        else:
            per_q[x["id"]] = "fail"
    # role "advisory" (JAY-168, Art Director faa5362a): answer is asked and logged as advisory_<verdict>, but never
    # counts toward its item or the check result (no fail, no review, and a missing answer is not INCOMPLETE).
    adv = {x["id"] for x in qs if x.get("role") == "advisory"}
    for k in adv:
        per_q[k] = "advisory_" + per_q[k]
    items = {}
    for x in qs:
        if x["id"] in adv:
            continue
        v = per_q[x["id"]]
        cur = items.get(x["item"], "not_visible")
        rank = {"not_visible": 0, "skipped": 0, "pass": 1, "review": 2, "missing": 3, "fail": 4}
        items[x["item"]] = max(cur, {"skipped": "not_visible", "not_measurable": "not_visible"}.get(v, v), key=rank.get)
    vs = set(items.values())
    res = ("FAIL" if "fail" in vs else "INCOMPLETE" if "missing" in vs else "REVIEW" if "review" in vs
           else "PASS" if "pass" in vs else "NOT_VISIBLE")
    return res, items, per_q
