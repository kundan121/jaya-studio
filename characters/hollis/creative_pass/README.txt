HUMAN CREATIVE PASS: Hollis
==========================
Why: art made only by an AI generally can't be copyrighted; documented human creative work on it can. This folder is where you do
and record that work. The full guide is the Paperclip document "creative-pass-guide" on task JAY-6 (this page is the short version).

START HERE: KRITA_QUICKSTART.txt. The starter files are in kra/ (START_<name>_<view>.ora): the AI image is the locked bottom layer and
the redraw layers are empty. The locked colours are in <name>_locked_palette.gpl (import it once in Krita's Palette docker).
Helper commands (facts report, log) are in the quickstart. Python scripts cannot do the creative part: the drawing is yours.

The four jobs, on a copy of each source view (sources/ holds the AI images; never edit them, work on copies in Krita):
  1. FACE      redraw the face on face_closeup and front: eyes, brows, nose and mouth and the tabby markings: three short forehead stripes, a spot above each eye, two thin stripes per cheek and the brown ear rims, the same on both sides, by hand, symmetric.
  2. TAIL      redraw the tail: keep the oatmeal tail with exactly 5 tabby-brown rings and a long solid tabby-brown tip, evenly spaced, the same in every view.
  3. HANDS     redraw both hands and the bare feet: four fingers and a thumb, five toes, plain oatmeal with no stripes, simple shapes.
  4. OUTFIT    tidy the cardigan hem, ribbed cuffs and collar so it matches in front, three-quarter, side and back.

Rules: keep the design (palette, proportions, outfit are locked; ask first if you want a change). No other AI tools (no generative
fill, no AI upscale). Never copy or trace another character. Keep every original.

Save:  kra/YYYYMMDD_<view>_v1.kra (keep layers) | masters/YYYYMMDD_<view>_master.png | evidence/ (screen recording or dated screenshots)
Log:   one row per view in creative_pass_log.csv, and at the end the sign-off line:
       "I made the creative changes listed above myself. Name, date."
Tell the Art Director when Hollis is done: the masters are then checked against the Bible, checksummed, and used as the primary references.
