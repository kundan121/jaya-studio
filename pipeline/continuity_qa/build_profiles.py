r"""Build the Continuity QA profile of each lead from the files behind its Character Bible (JAY-9, plan 4.5).

Run: D:\studio_media\envs\comfy\python.exe -I build_profiles.py
Writes profiles\<lead>.json. Re-run whenever a Bible source file changes; the profile records the sha256 of every
source so a stale profile is detectable. Thresholds are the Art Director's (Bible section 8); this script copies
them, it does not invent them. Identity thresholds stay null until calibrate.py proposes one and it is approved.
"""
import hashlib
import json
import os
import re

ROOT = r"D:\youtube_channel\characters"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles")

# Check 1 gate region and its pixel mask (hue degrees HSV, min saturation, min value), from tools/palette_check.py v2.
GATE = {
    "hollis": dict(region="cardigan", hue=(90, 170), smin=0.25, vmin=0.10),
    "mosh": dict(region="hoodie", hue=(35, 60), smin=0.45, vmin=0.45),
}
# Check 2 advisory regions: Lab ranges (L, chroma, hue or None) from tools/palette_regions.py, used without the
# pick-specific boxes. palette_id links to palette.json.
ADVISORY = {
    "hollis": [
        ("fur", "fur", (60, 80), (14, 32), (55, 90)),
        ("markings", "markings", (18, 40), (5, 20), (35, 100)),
        ("shirt", "shirt", (82, 100), (2.5, 12), None),
        ("trousers", "trousers", (0, 20), (0, 12), None),
        ("eyes", "eyes", (60, 90), (40, 90), (95, 125)),
    ],
    "mosh": [
        ("fur", "fur", (38, 66), (4, 18), (30, 90)),
        ("dark", "dark", (0, 26), (0, 14), None),
        ("cream", "cream", (72, 100), (6, 30), (55, 100)),
    ],
}
# Bible section 8: the identity references are the turnaround and the 16 expressions.
REF_KEYS = ["turn_front", "turn_34", "turn_side", "turn_back"] + [f"expr_{i:02d}_" for i in range(16)]
PROPORTION_GATES = ["heads_tall", "body_width_over_figure", "shoulder_width_over_head_width"]


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def checklist(md, title):
    """Numbered items under the bold heading that starts with `title`."""
    m = re.search(r"\*\*" + re.escape(title) + r".*?\*\*(.*?)(?:\n\*\*|\Z)", md, re.S)
    if not m:
        raise SystemExit(f"checklist '{title}' not found")
    return [re.sub(r"^\d+\.\s*", "", ln).strip() for ln in m.group(1).splitlines() if re.match(r"^\d+\.\s", ln.strip())]


FROZEN_MARK = "Approved and frozen at v1.0"  # 90_record_open.md approval line (JAY-74, card 59413413, 7 Dec 2026)
CLIP = "clip-vit-l-14-laion2b"
TARGETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check4_targets.json")


def v1_state(lead, base, sel):
    """For a frozen Bible: status line, check-3 thresholds and check-4 targets as the owner approved them on JAY-74.
    Returns None for a draft Bible."""
    rec = open(os.path.join(base, "bible_draft", "90_record_open.md"), encoding="utf-8").read()
    if FROZEN_MARK not in rec:
        return None
    if not os.path.exists(TARGETS):
        raise SystemExit("Bible is v1.0 but check4_targets.json is missing: run measure_check4_targets.py first")
    t = json.load(open(TARGETS, encoding="utf-8"))["leads"][lead]
    master = os.path.join(base, "sheets", sel["turn_front"])
    if t["master_sha256"] != sha(master):
        raise SystemExit(f"{lead}: check4_targets.json was measured on a different front master; re-run measure_check4_targets.py")
    return {"status": "v1.0: Bible frozen on 7 Dec 2026 (owner card 59413413 on JAY-74). Valid for publishing.",
            "threshold": {"dinov2-base": None, CLIP: 0.80},
            "targets": t["targets"], "targets_source": f"check4_targets.json (mean of 4 crops of {os.path.basename(master)})"}


def build(lead):
    base = os.path.join(ROOT, lead)
    src = {k: os.path.join(base, p) for k, p in {
        "palette": "palette.json", "proportions": "proportions.json", "selected": r"sheets\selected.json",
        "qa_md": r"bible_draft\50_qa.md"}.items()}
    pal = json.load(open(src["palette"], encoding="utf-8"))
    prop = json.load(open(src["proportions"], encoding="utf-8"))
    sel = json.load(open(src["selected"], encoding="utf-8"))
    md = open(src["qa_md"], encoding="utf-8").read()
    hexes = {c["id"]: c["hex"] for c in pal["colours"]}
    refs = []
    for k in REF_KEYS:
        hit = [v for kk, v in sel.items() if (kk == k or (k.endswith("_") and kk.startswith(k))) and isinstance(v, str)]
        if len(hit) != 1:
            raise SystemExit(f"{lead}: reference {k} not found once in selected.json")
        p = os.path.join(base, "sheets", hit[0])
        refs.append({"view": k.rstrip("_"), "file": p, "sha256": sha(p)})
    g = GATE[lead]
    v1 = v1_state(lead, base, sel)
    p = _build(lead, src, pal, prop, md, hexes, refs, g)
    if v1:
        p["status"] = v1["status"]
        c3 = p["check3_identity"]
        c3.update(threshold=v1["threshold"], gate=[CLIP], info_only=["dinov2-base"],
                  threshold_note="CLIP >= 0.80 for both leads (owner card 59413413 on JAY-74). DINOv2 is recorded for "
                                 "information only. To be replaced by the 5th percentile of approved pilot shots, with the owner's approval.")
        c4 = p["check4_proportions"]
        c4["targets"] = v1["targets"]
        c4["targets_source"] = v1["targets_source"]
        c4["hand_measured_proportions_json"] = {k: prop["metrics"][k] for k in PROPORTION_GATES}
        p["sources"]["check4_targets"] = {"file": TARGETS, "sha256": sha(TARGETS)}
    return p


def _build(lead, src, pal, prop, md, hexes, refs, g):
    return {
        "lead": lead,
        "status": "DRAFT: built from unfrozen Bible sources. Not valid for publishing until the Bible is v1.0.",
        "sources": {k: {"file": v, "sha256": sha(v)} for k, v in src.items()},
        "check1_palette_gate": {"region": g["region"], "hex": hexes[g["region"]], "mask_hsv": {"hue": g["hue"], "smin": g["smin"], "vmin": g["vmin"]},
                                "max_dE": 8.0, "max_hue_deg": 6.0, "min_pixels": 500},
        "check2_palette_advisory": {"max_dE": 12.0, "min_pixels": 200, "regions": [
            {"region": r, "hex": hexes[pid], "L": L, "C": C, "h": h} for r, pid, L, C, h in ADVISORY[lead]]},
        "check3_identity": {"references": refs, "models": ["dinov2-base", "clip-vit-l-14-laion2b"],
                            "threshold": {"dinov2-base": None, "clip-vit-l-14-laion2b": None},
                            "threshold_note": "null until calibrated and approved; while null the check cannot pass"},
        "check4_proportions": {"tolerance": prop.get("qa_tolerance_default", 0.1),
                               "targets": {k: prop["metrics"][k] for k in PROPORTION_GATES},
                               # Art Director, JAY-61 (7 Dec 2026): only these two gate; the shoulder ratio is
                               # reported and flagged for contact-sheet review beyond +-15 %, never blocking.
                               "gate": ["heads_tall", "body_width_over_figure"],
                               "advisory": {"shoulder_width_over_head_width": {"review_beyond": 0.15}},
                               "decision": "JAY-61 Art Director decisions on check 4 v2, 2026-12-07",
                               "applies_to": "only frames that pass the pose gate (whole body, standing on both feet, arms "
                                             "down, facing the viewer, unblocked); other frames are SKIPPED and logged "
                                             "with the failed gate field"},
        "check5_outfit": checklist(md, "Outfit checklist"),
        "check6_markings": checklist(md, "Markings checklist") if "**Markings checklist" in md else checklist(md, "Mask"),
    }


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for lead in GATE:
        p = build(lead)
        old = os.path.join(OUT, f"{lead}.json")
        if os.path.exists(old):  # owner decisions are kept across rebuilds (vlm_accepted: JAY-53, 7 Dec 2026)
            prev = json.load(open(old, encoding="utf-8"))
            for k in ("vlm_accepted", "vlm_accepted_record", "vlm_accepted_record_check4"):
                if k in prev:
                    p[k] = prev[k]
        with open(old, "w", encoding="utf-8") as f:
            json.dump(p, f, indent=1, ensure_ascii=False)
        print(lead, "refs", len(p["check3_identity"]["references"]), "outfit", len(p["check5_outfit"]),
              "markings", len(p["check6_markings"]))
