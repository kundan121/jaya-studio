r"""Measure the check-4 targets on the v1.0 front masters (JAY-9, after the v1.0 freeze on JAY-74).

Owner decision (JAY-74, card 59413413; Art Director's proposal): the check-4 target is check 4's own reading of
each lead's front master, averaged over four crop margins (full, pad8, pad60, pad150), which cancels the crop bias
(Hollis heads tall reads low by up to 6.4 %). Tolerance stays +-10 %, no range.

Run: D:\studio_media\envs\comfy\python.exe -I measure_check4_targets.py
Writes check4_targets.json next to this script (build_profiles.py reads it). Every crop must pass the pose gate;
if one is skipped the script stops, because a target from fewer crops would not be the approved method.
"""
import hashlib
import json
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402
import prop4  # noqa: E402
import vlm  # noqa: E402
sys.path.insert(1, os.path.dirname(HERE))
import atexit  # noqa: E402
import gpu_release  # noqa: E402
atexit.register(gpu_release.ollama_unload, [vlm.MODEL], why="measure_check4_targets.py")

CH = r"D:\youtube_channel\characters"
WHO = {"hollis": "Hollis, a tabby cat woman", "mosh": "Mosh, a raccoon man"}
KEYS = ("heads_tall", "body_width_over_figure", "shoulder_width_over_head_width")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    out = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "method": "JAY-74 card 59413413: mean of check 4's reading of the "
           "front master over crops full, pad8, pad60, pad150", "vlm_model": vlm.MODEL, "vlm_digest": vlm.model_digest(),
           "prop4_sha256": sha(os.path.join(HERE, "prop4.py")), "vlm_sha256": sha(os.path.join(HERE, "vlm.py")), "leads": {}}
    for lead in WHO:
        sel = json.load(open(os.path.join(CH, lead, "sheets", "selected.json"), encoding="utf-8"))
        master = os.path.join(CH, lead, "sheets", sel["turn_front"])
        img = Image.open(master).convert("RGB")
        prof = json.load(open(os.path.join(HERE, "profiles", f"{lead}.json"), encoding="utf-8"))
        crops = {}
        for name, im in (("full", img), ("pad8", q.autocrop(img, 8)), ("pad60", q.autocrop(img, 60)), ("pad150", q.autocrop(img, 150))):
            c = prop4.check4(im, WHO[lead], prof)
            if not c.get("ratios"):
                sys.exit(f"{lead} {name}: no measurement ({c['result']}, {c.get('skipped_because')}); targets not written")
            crops[name] = {k: round(c["ratios"][k], 4) for k in KEYS}
            print(lead, name, crops[name], flush=True)
        mean = {k: round(sum(v[k] for v in crops.values()) / len(crops), 4) for k in KEYS}
        pj = json.load(open(os.path.join(CH, lead, "proportions.json"), encoding="utf-8"))
        out["leads"][lead] = {"master": master, "master_sha256": sha(master), "crops": crops, "targets": mean,
                              "hand_measured_proportions_json": {k: pj["metrics"][k] for k in KEYS},
                              "spread": {k: round(max(v[k] for v in crops.values()) / min(v[k] for v in crops.values()) - 1, 4) for k in KEYS}}
        print(lead, "TARGETS", mean, "hand-measured", out["leads"][lead]["hand_measured_proportions_json"], flush=True)
    p = os.path.join(HERE, "check4_targets.json")
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("->", p)


if __name__ == "__main__":
    main()
