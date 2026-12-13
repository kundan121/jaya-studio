#!/usr/bin/env bash
# JAY-16 final assembly in three phases. Run from Git Bash:  bash finalize.sh A | B | C
# Run it only after every view is chosen (mk_pick.py show <lead> says 41 of 41 for both) and the renders have finished.
#   A  palette stats, the 5 model sheets per lead, silhouette test, training manifest + asset register, creative-pass folders
#   B  upload the sheets + silhouette to the task (attachments + work products) -> <lead>/model_sheet/links.json
#   C  build both Character Bible markdown files with the image links, and the creative-pass guide copy, into scratch for a last read
# Posting the documents is a separate step (put_document.py), after you have read the built files.
set -euo pipefail
PY="/d/studio_media/envs/comfy/python.exe"   # Pillow, numpy, scipy
PY3="$PY"                                    # HTTP and JSON (was C:\Python315; switched to the studio env 7 Dec 2026, JAY-3)
T="/d/youtube_channel/characters/tools"
R="D:/youtube_channel/characters"
SIL_DIR="D:/youtube_channel/characters/review_silhouette"
S="${PAPERCLIP_TASK_SCRATCH_DIR:-/tmp}"

phase="${1:-}"
case "$phase" in
A)
  for w in hollis mosh; do
    echo "=== $w: all 41 views chosen? ==="
    "$PY" -I -X utf8 "$T/mk_pick.py" show $w | head -n 1
    echo "=== $w: palette stats ==="
    "$PY" -I -X utf8 "$T/palette_stats.py" $w --json "$R/$w/review/palette_stats.json" | tail -n 3
    echo "=== $w: sheets ==="
    "$PY" -I -X utf8 "$T/mk_sheets.py" $w --draft
  done
  echo "=== silhouette test ==="
  "$PY" -I -X utf8 "$T/mk_silhouette.py" --out "$SIL_DIR"
  for w in hollis mosh; do
    echo "=== $w: training manifest + asset register ==="
    "$PY" -I -X utf8 "$T/mk_manifest.py" $w --register
    echo "=== $w: creative-pass folder ==="
    "$PY" -I -X utf8 "$T/mk_creative_pass.py" $w
  done
  ;;
B)
  for w in hollis mosh; do
    "$PY3" -I - "$w" "$S/spec_$w.json" <<'PYEND'
import json, sys
who, out = sys.argv[1], sys.argv[2]
R = "D:/youtube_channel/characters"
N = who.capitalize()
items = [
 ("1_turnaround",   f"{R}/{who}/model_sheet/{who}_1_turnaround.jpg",     f"{N}: model sheet 1 of 5, turnaround (DRAFT, not frozen)",       "Front, three-quarter, side and back on one ground line with proportion guide lines and the measured palette."),
 ("2_expressions",  f"{R}/{who}/model_sheet/{who}_2_expressions.jpg",    f"{N}: model sheet 2 of 5, 16 expressions (DRAFT, not frozen)",   "Sixteen head-and-shoulders expressions with the same framing and colours."),
 ("3_poses",        f"{R}/{who}/model_sheet/{who}_3_poses.jpg",          f"{N}: model sheet 3 of 5, 12 action poses (DRAFT, not frozen)",  "Twelve full-body action poses."),
 ("4_hands_mouths", f"{R}/{who}/model_sheet/{who}_4_hands_mouths.jpg",   f"{N}: model sheet 4 of 5, hands and mouth chart (DRAFT, not frozen)", "Hands, and eight mouth shapes (a reference for reactions; Channel A has no dialogue)."),
 ("5_dos_donts",    f"{R}/{who}/model_sheet/{who}_5_dos_donts.jpg",      f"{N}: model sheet 5 of 5, do and don't (DRAFT, not frozen)",     "On-model examples and real rejected takes with the reason for each."),
 ("silhouette",     f"{R}/review_silhouette/silhouette_test.jpg",         "Silhouette test: Hollis vs Mosh (DRAFT)",                          "Both leads as solid black shapes at one height, then as small thumbnails."),
]
json.dump([dict(key=k, path=p, title=t, summary=s) for k, p, t, s in items], open(out, "w", encoding="utf-8"), indent=1)
print("spec written", out)
PYEND
    "$PY3" -I "$T/upload_attachment.py" "$S/spec_$w.json" "$R/$w/model_sheet/links.json"
  done
  ;;
C)
  for w in hollis mosh; do
    "$PY" -I -X utf8 "$T/build_bible.py" $w --links "$R/$w/model_sheet/links.json" --out "$S/character-bible-$w.md"
  done
  cp "/d/youtube_channel/characters/creative_pass_guide.md" "$S/creative-pass-guide.md"
  ls -la "$S"/character-bible-*.md "$S"/creative-pass-guide.md
  ;;
*)
  echo "usage: bash finalize.sh A|B|C" >&2
  exit 2
  ;;
esac
