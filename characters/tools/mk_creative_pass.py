r"""Set up the human creative-pass folder for a lead (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I mk_creative_pass.py <hollis|mosh>

Creates characters/<who>/creative_pass/ :
    sources/   COPIES of the AI source views the pass starts from (the selected front, three-quarter, side and back views, a
               neutral face close-up and the hands), plus SHA256.txt. The originals stay in sheets/ and are never touched.
    kra/       empty: layered .kra files go here   (YYYYMMDD_<view>_v1.kra)
    masters/   empty: final PNG exports go here    (YYYYMMDD_<view>_master.png)
    evidence/  empty: screen recording or timestamped screenshots of the main steps
    creative_pass_log.csv   header only; one row per view
    README.txt              the four jobs in one page and the rules; the full guide is the Paperclip document creative-pass-guide
Existing files are never overwritten (a second run only adds what is missing).
"""
import hashlib
import json
import os
import shutil
import sys

ROOT = r"D:\youtube_channel\characters"
SOURCES = [("front", "turn_front"), ("three_quarter", "turn_34"), ("side", "turn_side"), ("back", "turn_back"), ("face_closeup", "mouth_closed"), ("hands", "hands")]

README = """HUMAN CREATIVE PASS: {who}
==========================
Why: art made only by an AI generally can't be copyrighted; documented human creative work on it can. This folder is where you do
and record that work. The full guide is the Paperclip document "creative-pass-guide" on task JAY-16 (this page is the short version).

START HERE: KRITA_QUICKSTART.txt. The starter files are in kra/ (START_<name>_<view>.ora): the AI image is the locked bottom layer and
the redraw layers are empty. The locked colours are in <name>_locked_palette.gpl (import it once in Krita's Palette docker).
Helper commands (facts report, log) are in the quickstart. Python scripts cannot do the creative part: the drawing is yours.

The four jobs, on a copy of each source view (sources/ holds the AI images; never edit them, work on copies in Krita):
  1. FACE      redraw the face on face_closeup and front: eyes, brows, nose and mouth{face_extra}, by hand, symmetric.
  2. TAIL      redraw the tail: {tail}.
  3. HANDS     redraw both hands and the bare feet: four fingers and a thumb, five toes, fur-coloured, simple shapes.
  4. OUTFIT    tidy the {outfit} so it matches in front, three-quarter, side and back.

Rules: keep the design (palette, proportions, outfit are locked; ask first if you want a change). No other AI tools (no generative
fill, no AI upscale). Never copy or trace another character. Keep every original.

Save:  kra/YYYYMMDD_<view>_v1.kra (keep layers) | masters/YYYYMMDD_<view>_master.png | evidence/ (screen recording or dated screenshots)
Log:   one row per view in creative_pass_log.csv, and at the end the sign-off line:
       "I made the creative changes listed above myself. Name, date."
Tell the Art Director when {who} is done: the masters are then checked against the Bible, checksummed, and used as the primary references.
"""
DETAILS = {
    # 1 Dec 2026: Hollis has no stripes, no rings and no dark tip (user chose the Story Bible); Mosh keeps 3 rings and a dark tip cap
    "hollis": dict(tail="plain oatmeal tan from base to tip, no rings, no stripes and no dark tip: a clean, slender shape", face_extra=" (she has no stripes, spots or markings)", outfit="cardigan hem, ribbed cuffs and collar"),
    "mosh": dict(tail="paint the locked ring pattern: 3 dark rings and a dark tip cap", face_extra=" and the mask markings", outfit="hoodie pocket, drawstrings and sleeve cuffs"),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    who = sys.argv[1]
    D = rf"{ROOT}\{who}"
    CP = rf"{D}\creative_pass"
    sel = json.load(open(rf"{D}\sheets\selected.json", encoding="utf-8"))
    for sub in ("sources", "kra", "masters", "evidence"):
        os.makedirs(rf"{CP}\{sub}", exist_ok=True)
    lines = []
    for name, view in SOURCES:
        if view not in sel:
            print(f"skip {name}: {view} is not selected yet")
            continue
        src = rf"{D}\sheets\{sel[view]}"
        dst = rf"{CP}\sources\{who}_{name}_AI.png"
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
        lines.append(f"{sha(dst)}  {os.path.basename(dst)}   (copy of sheets/{sel[view]})")
    open(rf"{CP}\sources\SHA256.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log = rf"{CP}\creative_pass_log.csv"
    if not os.path.exists(log):
        open(log, "w", encoding="utf-8", newline="").write("date,view,source file (AI),master file,what you changed and why,tool,minutes,your name\n")
    rd = rf"{CP}\README.txt"
    if not os.path.exists(rd):
        open(rd, "w", encoding="utf-8").write(README.format(who=who.capitalize(), **DETAILS[who]))
    print(f"{who}: {len(lines)} source copies in {CP}\\sources")


if __name__ == "__main__":
    main()
