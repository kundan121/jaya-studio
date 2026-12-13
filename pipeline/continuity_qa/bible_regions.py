r"""Framing step (vlm.regions) on the Mosh Bible views, as run_qa.py does before M-O2a; for eval_forearm / summarise.
Writes D:\studio_media\logs\continuity_qa\forearm_bible_regions.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image  # noqa: E402
import qa_lib as q  # noqa: E402
import vlm  # noqa: E402
import eval_forearm as ev  # noqa: E402

out = {}
for k, f in ev.bible_jobs():
    reg, meta = vlm.regions(q.autocrop(Image.open(f).convert("RGB")), "Mosh, a raccoon man")
    out[k] = reg
    print(k, reg["forearms"], flush=True)
json.dump(out, open(r"D:\studio_media\logs\continuity_qa\forearm_bible_regions.json", "w", encoding="utf-8"), indent=1)
vlm.unload()
