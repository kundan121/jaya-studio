r"""JAY-6, 7 Dec 2026: README for Hollis's TABBY creative-pass kit (the design restored on the owner's decision of 6 Dec 2026).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 _jay6_tabby_kit.py
Reuses the README template in mk_creative_pass.py with tabby wording. Writes only creative_pass\README.txt, and only if it does not exist.
The sources (copied back from _archive_v1_tabby) and their SHA256.txt are not touched. Starter files: run `cp_kit.py prep hollis` after this.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mk_creative_pass as m

TABBY = dict(
    tail="keep the oatmeal tail with exactly 5 tabby-brown rings and a long solid tabby-brown tip, evenly spaced, the same in every view",
    face_extra=" and the tabby markings: three short forehead stripes, a spot above each eye, two thin stripes per cheek and the brown ear rims, the same on both sides",
    outfit="cardigan hem, ribbed cuffs and collar",
)
rd = rf"{m.ROOT}\hollis\creative_pass\README.txt"
if os.path.exists(rd):
    sys.exit(f"exists, not touched: {rd}")
text = m.README.format(who="Hollis", **TABBY).replace("on task JAY-16", "on task JAY-6")
text = text.replace("four fingers and a thumb, five toes, fur-coloured", "four fingers and a thumb, five toes, plain oatmeal with no stripes")
open(rd, "w", encoding="utf-8").write(text)
print("wrote", rd)
