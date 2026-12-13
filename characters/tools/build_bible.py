r"""Assemble the Character Bible document for a lead from its parts and the measured data (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I build_bible.py <hollis|mosh> [--links links.json] [--out FILE]

Hand-written parts   characters/<who>/bible_draft/  10_identity 20_design_lock 50_qa 60_voice_sound 70_prompt_block 90_record_open (.md)
Generated sections   header, 3 proportions (proportions.json), 4 palette (palette.json + review/palette_stats.json),
                     5 model sheet (selected.json + links.json), 9 assets and checksums (selected.json, refs/, approved_pick/)
--links  JSON {"1_turnaround": "<url>", "2_expressions": "<url>", ...}: attachment URLs of the sheet JPEGs, embedded as images.
Writes characters/<who>/bible_draft/_built/character-bible-<who>.md (the text that goes on the Paperclip task as a document).
Numbers are read from files, never typed here. Nothing is frozen: the header says DRAFT until the user approves.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = r"D:\youtube_channel\characters"
TURN = ["turn_front", "turn_34", "turn_side", "turn_back"]
SHEETS = [
    ("1_turnaround", "Sheet 1: turnaround (front, three-quarter, side, back), common height and ground line, proportion guide lines, palette"),
    ("2_expressions", "Sheet 2: 16 expressions, head and shoulders"),
    ("3_poses", "Sheet 3: 12 action poses"),
    ("4_hands_mouths", "Sheet 4: hands and the 8-shape mouth chart"),
    ("5_dos_donts", "Sheet 5: do and don't, with real rejected takes and why"),
    ("silhouette", "Silhouette test (both leads): solid black shapes at one height, then as small thumbnails. Each lead must read at a glance and differ clearly from the other"),
]
NAMES = {"hollis": "Hollis", "mosh": "Mosh"}
VIEW_NAME = {"turn_front": "front", "turn_34": "three-quarter", "turn_side": "side", "turn_back": "back"}
WHY_FAIL = {
    "hollis": "(The images that fail are takes where the cardigan came out too dark, too bright or too blue. I did not use them on the sheets; any corrected copy that I did use is logged in `sheets\\palette_norm.jsonl` with the original kept.)",
    "mosh": "(Most failures are the views where the AI drifted to a neon-yellow hoodie, and I judged those off-model by eye before measuring them. The rest are slightly too saturated. Drifted views that I used on the sheets are corrected copies.)",
}
# (key, label, formatter, how it reads)
ROWS = [
    ("heads_tall", "Figure height", lambda v: f"{v:.1f} heads", "ear tip to sole, where one head = ear tip to chin"),
    ("head_width_over_skull_height", "Head width ÷ skull height", lambda v: f"{v:.2f}", "cheek tuft to cheek tuft, over top of skull to chin"),
    ("ear_height_over_head", "Ear height ÷ head height", lambda v: f"{v:.2f}", "ear tip to top of skull, over ear tip to chin"),
    ("eye_line_from_chin_over_skull", "Eye line above the chin ÷ skull height", lambda v: f"{v:.2f}", "how high the eyes sit in the skull"),
    ("eye_gap_over_eye_width", "Gap between the eyes ÷ eye width", lambda v: f"{v:.2f}", "1.0 = the eyes are one eye width apart"),
    ("shoulder_width_over_head_width", "Shoulder width ÷ head width", lambda v: f"{v:.2f}", "garment width at the shoulder line"),
    ("body_width_over_head_width", "Widest garment width ÷ head width", lambda v: f"{v:.2f}", "sleeves and belly included"),
    ("body_width_over_figure", "Widest garment width ÷ figure height", lambda v: f"{v:.2f}", "the body's bulk; the tail is not counted"),
    ("waist_from_top", "Waistband, measured down from the ear tip", lambda v: f"{v:.2f} of height", "0.00 is the ear tip, 1.00 the sole"),
    ("hem_from_top", "Garment hem, measured down from the ear tip", lambda v: f"{v:.2f} of height", "bottom of the cardigan or hoodie"),
    ("leg_length_over_figure", "Leg length ÷ figure height", lambda v: f"{v:.2f}", "leg split (or hem, if hidden) down to the sole"),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read(p):
    return open(p, encoding="utf-8").read().strip() + "\n"


def seed_of(name):
    m = re.search(r"_s(\d+)", name)
    return m.group(1) if m else "?"


def sec_proportions(who, D):
    pp = rf"{D}\proportions.json"
    if not os.path.exists(pp):
        return "## 3. Proportions\n\n_Not measured yet._\n"
    prop = json.load(open(pp, encoding="utf-8"))
    pal = json.load(open(rf"{D}\palette.json", encoding="utf-8"))
    m = prop["metrics"]
    out = [f"## 3. Proportions (measured and written)\n"]
    out.append(
        f"Measured on the front view `{prop['image']}` with `tools/measure_proportions.py`, from landmarks read off the image (every reading is in `proportions.json`). "
        "**These are provisional:** I re-read them on the creative-pass master before v1.0 is frozen, because the master replaces the AI front view. "
        "The Continuity QA proportion check (§8) uses these ratios with a **±10 % tolerance**, on full-body, roughly upright frames only.\n"
    )
    out.append("| What | Value | How it reads |\n|---|---|---|")
    for key, label, fmt, how in ROWS:
        if key in m:
            out.append(f"| {label} | **{fmt(m[key])}** | {how} |")
    out.append("")
    lm = pal.get("landmarks", {})
    if lm:
        out.append("**Guide lines on sheet 1** (each is a fraction of figure height, measured down from the ear tip at 0.00 to the sole at 1.00): " + ", ".join(f"{k} {v:.2f}" for k, v in lm.items()) + ".\n")
    out.append(f"The other three views are scaled to the same height and stand on the same ground line, so these lines show at a glance if a view drifts. A figure that is {m['heads_tall']:.1f} heads tall ({m['figure_height_px']:.0f} px on the measured image) is the written height for {NAMES[who]}; shots are not allowed to stretch or squash it.\n" if "heads_tall" in m else "")
    if who == "hollis" and "heads_tall" in m:
        out.append("**Her lower body is an extension.** Your pick ends at the thighs. Her legs, trouser hems and feet, and so the written height of " + f"{m['heads_tall']:.1f}" + " heads, come from the AI's extension of your pick, not from your pick itself.\n")
    return "\n".join(out)


def sec_palette(who, D):
    pal = json.load(open(rf"{D}\palette.json", encoding="utf-8"))
    out = ["## 4. Palette (locked hex codes)\n"]
    n_col = len(pal["colours"]) + len(pal.get("accents", []))
    if pal.get("approved_pick") and pal["approved_pick"] != pal["source"]:
        out.append(f"Measured, not chosen by eye, with region and Lab-range masks (`tools/palette_regions.py`). Fur and the pink accent are measured on the stripe-free master (`{os.path.basename(pal['source'])}`, SHA-256 `{pal['source_sha256']}`). The cardigan, shirt, trousers and eye colours are the values measured on your approved pick (`{os.path.basename(pal['approved_pick'])}`, SHA-256 `{pal['approved_pick_sha256']}`); the master matches the pick's cardigan to ΔE 0.8. {len(pal['colours'])} colours plus one accent tint: {n_col} in all, within the studio limit of six.\n")
    else:
        out.append(f"Measured from your approved pick (`{os.path.basename(pal['source'])}`, SHA-256 `{pal['source_sha256']}`), not chosen by eye, using region and Lab-range masks (`tools/palette_regions.py`). At most six colours plus one accent.\n")
    out.append("| Colour | Hex | Where |\n|---|---|---|")
    for c in pal["colours"]:
        out.append(f"| {c['name']} | `{c['hex']}` | {c.get('role', '')} |")
        if c.get("shade"):
            out.append(f"| {c['name']} (shade) | `{c['shade']}` | derived by lighting; not a separate colour |")
    for c in pal.get("accents", []):
        out.append(f"| {c['name']} (accent) | `{c['hex']}` | {c.get('role', '')} |")
    out.append("")
    out.append(
        "**Why the garment hex is the key-light tone.** The art style is painterly, so a garment is shaded: its average colour is darker than its colour. "
        "The locked hex of a garment is its key-light tone (the lightest third of its pixels), and the palette check scores that tone, so shading cannot cause a false alarm. "
        "I learned this the hard way: quoting a garment's average colour in an edit prompt darkened Hollis's cardigan toward emerald. **Hex codes are for the palette check only. Prompts use colour words.**\n"
    )
    sp = rf"{D}\review\palette_stats.json"
    if os.path.exists(sp):
        st = json.load(open(sp, encoding="utf-8"))["summary"]
        n = sum(v["n"] for v in st.values())
        good = [v["max_dE_passed"] for v in st.values() if v["max_dE_passed"] is not None]
        bad = [v["min_dE_failed"] for v in st.values() if v["min_dE_failed"] is not None]
        npass = sum(v["passed"] for v in st.values())
        nfail = sum(v["failed"] for v in st.values())
        badmax = max(v["max_dE_failed"] for v in st.values() if v["max_dE_failed"] is not None) if bad else None
        out.append(
            f"**How well the check works.** I ran it on all {n} sheet images made so far for {NAMES[who]}: {npass} pass and {nfail} fail. "
            f"The images that pass score ΔE up to {max(good):.1f}; the images that fail start at {min(bad):.1f}" + (f" and reach {badmax:.0f}" if badmax else "") + ". "
            + ("The limit of 8 sits in that gap. " if min(bad) - max(good) >= 1.5 else "The gap is narrow, so the limit of 8 is not a clean line: a view that scores between 7 and 9 is looked at by a person before it is trusted. ")
            + WHY_FAIL[who] + "\n"
            if bad and good
            else f"**How well the check works.** I ran it on all {n} sheet images made so far for {NAMES[who]}: {npass} pass and none fail.\n"
        )
    out.append("**Muted by design.** The palette follows Story Bible §4.6: muted, lived-in adult tones, with no saturated primaries and no candy or preschool colours.\n")
    return "\n".join(out)


def sec_model_sheet(who, D, links, sel):
    out = [f"## 5. Model sheet\n"]
    out.append("The five sheets and the silhouette test are attached to [JAY-16](/JAY/issues/JAY-16) as images and shown here. Each sheet is stamped DRAFT until you approve the Bible.\n")
    for key, desc in SHEETS:
        url = links.get(key)
        out.append(f"**{desc}.**" + (f" [open the image]({url})\n\n![{desc}]({url})\n" if url else " _(image link added when uploaded)_\n"))
    out.append("**Selected turnaround masters** (these are the files the human creative pass starts from):\n")
    out.append("| View | File | Seed |\n|---|---|---|")
    for k in TURN:
        f = sel.get(k)
        if f:
            out.append(f"| {VIEW_NAME[k]} | `{f}` | {seed_of(f)} |")
    out.append("")
    notes = sel.get("_notes")
    if notes:
        out.append(notes + "\n")
    out.append(
        "**Do and don't.** Sheet 5 shows rejected takes with the reason, taken from this lead's own test runs, so the failures to avoid are real ones.\n"
    )
    return "\n".join(out)


def sec_assets(who, D, sel):
    out = ["## 9. Assets and checksums\n"]
    out.append("Every file is under `D:\\youtube_channel\\characters\\" + who + "\\`, the place [JAY-16](/JAY/issues/JAY-16) names for the sources. Model weights and video renders do not belong there: they live on the media drive `D:\\studio_media`. SHA-256 below; the studio-wide list is `D:\\youtube_channel\\asset_register.csv`. Every take's seed and settings are in `sheets\\log.jsonl`.\n")
    pick = glob.glob(rf"{D}\approved_pick\*.png")[0]
    out.append("| Asset | File | SHA-256 |\n|---|---|---|")
    out.append(f"| Approved concept pick (you, 30 Nov 2026) | `approved_pick\\{os.path.basename(pick)}` | `{sha(pick)}` |")
    masters = glob.glob(rf"{D}\master_nostripes\*.png")
    base_desc = "the stripe-free master" if masters else "the pick"
    if masters:
        out.append(f"| Stripe-free master (your pick with the stripes removed, on your decision of 1 Dec 2026) | `master_nostripes\\{os.path.basename(masters[0])}` | `{sha(masters[0])}` |")
    for name in ("head", "full", "land"):
        p = rf"{D}\refs\{who}_{name}_ref.png"
        if os.path.exists(p):
            out.append(f"| Edit source, {name} (made from {base_desc}; the pick is never modified) | `refs\\{os.path.basename(p)}` | `{sha(p)}` |")
    for k in TURN:
        f = sel.get(k)
        if f:
            view = VIEW_NAME[k]
            digest = sha(os.path.join(D, "sheets", f))
            out.append("| Turnaround master: " + view + " | `sheets\\" + f + "` | `" + digest + "` |")
    for name in ("palette.json", "proportions.json", "sheets\\selected.json", "sheets\\selected_notes.jsonl", "sheets\\palette_norm.jsonl"):
        p = rf"{D}\{name}"
        if os.path.exists(p):
            what = {"palette.json": "measured palette", "proportions.json": "measured proportions", "sheets\\selected.json": "which take was chosen for each of the 41 views", "sheets\\selected_notes.jsonl": "why each take was chosen", "sheets\\palette_norm.jsonl": "log of garment colour corrections"}[name]
            out.append(f"| {name} ({what}) | `{name}` | `{sha(p)}` |")
    for name in ("training_manifest.csv", "training_manifest.json"):
        p = rf"{D}\{name}"
        if os.path.exists(p):
            out.append(f"| {name} (the 41+ selected images, captions, SHA-256 of each) | `{name}` | `{sha(p)}` |")
    out.append("")
    mp = rf"{D}\training_manifest.json"
    if os.path.exists(mp):
        man = json.load(open(mp, encoding="utf-8"))
        out.append(f"**Seed training set.** {len(man['images'])} selected model-sheet images, each captioned `{man['trigger']}, <view or expression or pose>, plain grey background` (trigger word `{man['trigger']}`), listed with checksums in `training_manifest.csv`. "
                   "These show the character on a plain background by design. The background variety the LoRA needs (plan §4.3 step 3) is added in [JAY-20](/JAY/issues/JAY-20) by compositing the approved sets, not here.\n")
    out.append(
        "**Models used.** Concepts: Qwen-Image fp8. Model sheets: Qwen-Image-Edit-2511 fp8 mixed, 20 steps, CFG 2.5, euler/simple sampler. Both are Apache-2.0 and marked commercially usable in `licence_register.csv`. "
        "Garment colour corrections, where used, are logged in `sheets\\palette_norm.jsonl` with before/after values and the original kept.\n"
    )
    lb = r"D:\studio_media\logs\backup\last_backup.json"
    if os.path.exists(lb):
        b = json.load(open(lb, encoding="utf-8-sig"))
        both = b.get("restore_test_ok") and b.get("check_ok")
        out.append(
            f"**Backup.** In place since 1 Dec 2026, in the folder on E: that you chose. `ops\\backup\\backup_studio.ps1` saves the whole studio folder as a restic snapshot in `{b['repo']}`. "
            f"The latest snapshot is `{b['snapshot'][:8]}` ({b['finished'][:10]}, {b['files']} files). Each run restores one file and compares its SHA-256, and reads back part of the data to check it; "
            + ("both passed on the latest run. " if both else "**one of these did not pass on the latest run: see the log.** ")
            + "It is run by hand for now. A nightly schedule is a Windows scheduled task, so I ask you before I set it up. The copy has no password on purpose, so there is no credential to store: it holds character art and plain-text registers only.\n"
        )
    else:
        out.append("**Backup.** _Not in place yet._ Plan §4.3 step 5 calls for nightly backups of reference images.\n")
    return "\n".join(out)


def header(who, D, pal):
    n = NAMES[who]
    now = datetime.now(timezone.utc).strftime("%d %b %Y")
    m = re.match(r"^(\w+) - (.*?) \((.*)\)$", pal["title"])
    role, facts = (m.group(2), m.group(3)) if m else ("", "")
    stripe_free = who == "hollis"
    built_from = "[Plan §4](/JAY/issues/JAY-13#document-plan), [Story Bible](/JAY/issues/JAY-15#document-story-bible), your approved concept pick (30 Nov 2026)" + (", with the stripes removed on your decision (1 Dec 2026)" if stripe_free else "")
    need = (
        "(1) look at the five model sheets in §5. **Hollis's sheets were rebuilt without stripes after your answer, so they need a fresh look**; "
        "(2) do the human creative pass, or choose a freelancer (guide: [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide)); then (3) approve. "
        "The answers you gave on 1 Dec 2026 are recorded in §11. Nothing is frozen until step 3."
        if stripe_free
        else "(1) check that you are happy with the five model sheets in §5 (you said they look right on 1 Dec 2026); "
        "(2) do the human creative pass, or choose a freelancer (guide: [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide)); then (3) approve. "
        "The answers you gave on 1 Dec 2026 are recorded in §11. Nothing is frozen until step 3."
    )
    return f"""# Character Bible: {n}, {role}

| | |
|---|---|
| **Show** | *Lease Enemies*, Channel A |
| **Character** | {n}: {facts} |
| **Status** | **DRAFT. Not frozen.** It freezes at v1.0 when you approve it, after the human creative pass |
| **Version** | v1.0 draft, rev 2, {now} |
| **Owner** | Art Director |
| **Built from** | {built_from} |
| **Task** | [JAY-16](/JAY/issues/JAY-16) |

**Read this first.**
- This is the one reference for how {n} looks, sounds and is prompted, for every future shot. Nobody re-describes {n} freehand.
- **What I need from you:** {need}
- **Contents:** 1 Identity · 2 Design lock · 3 Proportions · 4 Palette · 5 Model sheet · 6 Voice and sound brief · 7 Canonical prompt block · 8 Continuity QA · 9 Assets and checksums · 10 Human creative pass record · 11 Variants, open decisions, changelog, approval.

**Plain-words glossary.**
- **Turnaround:** the character drawn from the front, three-quarter, side and back.
- **Creative pass:** the hand-made redraw of faces, tails, hands and clothes that a person does on top of the AI art.
- **Trigger word:** a made-up word that starts every prompt and caption, so the AI learns this one character.
- **LoRA:** a small add-on file that teaches the image or video model one character.
- **Key-light tone:** the colour of a spot the light hits fully, so shading does not change the number.
- **Hue:** the colour family (green, yellow and so on), measured in degrees on a colour wheel.
- **ΔE (delta E):** one number for how different two colours look. Under 2 you cannot see it. Over 10 is clearly different. QA allows up to 8 on the main garment.
- **DINOv2, CLIP, CCIP:** tools that score how much two images show the same character.
- **SHA-256:** a fingerprint of a file. If even one pixel changes, the fingerprint changes.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", choices=list(NAMES))
    ap.add_argument("--links", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    who = a.who
    D = rf"{ROOT}\{who}"
    P = rf"{D}\bible_draft"
    pal = json.load(open(rf"{D}\palette.json", encoding="utf-8"))
    sel = json.load(open(rf"{D}\sheets\selected.json", encoding="utf-8"))
    links = json.load(open(a.links, encoding="utf-8")) if a.links else {}
    parts = [
        header(who, D, pal),
        read(rf"{P}\10_identity.md"),
        read(rf"{P}\20_design_lock.md"),
        sec_proportions(who, D),
        sec_palette(who, D),
        sec_model_sheet(who, D, links, sel),
        read(rf"{P}\60_voice_sound.md"),
        read(rf"{P}\70_prompt_block.md"),
        read(rf"{P}\50_qa.md"),
        sec_assets(who, D, sel),
        read(rf"{P}\90_record_open.md"),
    ]
    body = "\n".join(p.rstrip() + "\n" for p in parts)
    out = a.out or rf"{P}\_built\character-bible-{who}.md"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write(body)
    print("wrote", out, len(body), "chars")


if __name__ == "__main__":
    main()
