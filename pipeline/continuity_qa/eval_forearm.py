r"""Validation of the M-O2a pixel check (forearm_pixel.py), JAY-231 Art Director ruling 1859b8bb.
Sets:
  bible     every chosen Mosh view (selected.json), autocropped
  dark      the same views with the mid-grey fur pushed down to paw lightness (made in memory): a true negative
  clip      Mosh crops of today's LTX frames (bbox from the score logs) + the vision model's M-O2a verdict from the report
Writes D:\studio_media\logs\continuity_qa\forearm_eval_<tag>.jsonl and overlays in D:\studio_media\tmp\kfqa\forearm_<tag>\.
usage: python.exe -I eval_forearm.py [--tag v1] [--sets bible,dark,clip] [--limit N]
"""
import argparse, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import qa_lib as q  # noqa: E402
import forearm_pixel as fp  # noqa: E402
import vlm  # noqa: E402

CH = r"D:\youtube_channel\characters\mosh\sheets"
LOGS = r"D:\studio_media\logs\lora"
CLIP_LOGS = ["v3k403cAtwo_scores.jsonl", "v3k403cAtwo_s620206_8_scores.jsonl", "v3k403cAtwo_trim_scores.jsonl",
             "v3k403cAtwo_trimclip_scores_0.jsonl", "v3k403cAtwo_trimclip_scores_1.jsonl"]


def darken_fur(img):
    a = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    lab = q.srgb_to_lab(a)
    h, s, v = q.hsv(a)
    C = np.hypot(lab[..., 1], lab[..., 2])
    m = (lab[..., 0] >= 30) & (lab[..., 0] <= 72) & (C < 22) & ~((h >= 25) & (h <= 60) & (s >= 0.35))
    lin = q._lin(a)
    Y = lin @ q._Y
    target = 0.045  # L* ~ 25, a little lighter than the paw hex (L* ~ 15)
    k = np.where(m, np.clip(target / np.maximum(Y, 1e-4), 0, 1), 1.0)
    out = q._enc(np.clip(lin * k[..., None], 0, 1))
    return Image.fromarray((out * 255).round().astype(np.uint8))


def bible_jobs():
    sel = json.load(open(os.path.join(CH, "selected.json"), encoding="utf-8"))
    return [(k, os.path.join(CH, v)) for k, v in sel.items() if not k.startswith("_")]


def clip_jobs():
    seen, jobs = set(), []
    for f in CLIP_LOGS:
        p = os.path.join(LOGS, f)
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            if r.get("lead") != "mosh" or not r.get("bbox") or r["image"] in seen:
                continue
            seen.add(r["image"])
            vq = None
            try:
                fr = json.load(open(r["report"], encoding="utf-8"))["frames"][0]["checks"]["check5"]
                vq = {"verdict": fr["questions"].get("M-O2a"), "answer": fr["answers"].get("M-O2a"),
                      "forearms_in_frame": (fr.get("regions") or {}).get("forearms")}
            except Exception as e:  # noqa: BLE001
                vq = {"error": str(e)}
            jobs.append((f.replace("_scores", "").replace(".jsonl", "") + "|" + os.path.basename(r["image"]), r["image"], r["bbox"], vq))
    return jobs


def overlay(crop, res, path):
    im = crop.convert("RGB").copy()
    px = im.load()
    d = ImageDraw.Draw(im)
    for a in res["arms"]:
        m = a.get("_masks")
        x0, y0, x1, y1 = a["measure"]["box_px"]
        d.rectangle((x0, y0, x1, y1), outline=(0, 160, 255), width=2)
        if m:
            for name, col in (("forearm", (0, 255, 0)), ("paw", (255, 0, 0))):
                xs, ys = m[name]
                for x, y in zip(xs[::2], ys[::2]):
                    r, g, b = px[int(x), int(y)]
                    px[int(x), int(y)] = ((r + col[0]) // 2, (g + col[1]) // 2, (b + col[2]) // 2)
        sc = a["score"]
        # JAY-231 13 Dec: label the gated (shade-corrected) dE values; the v1-v7 overlays showed plain dE_fur as "dEf"
        d.text((x0 + 2, max(0, y0 - 12)), f"{sc['result']} step {sc.get('step_L')} dEfur(sh) {sc.get('dE_fur_shade')} dEpaw(sh) {sc.get('dE_paw_shade')}", fill=(255, 255, 0))
    im.save(path)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="v1"); ap.add_argument("--sets", default="bible,dark,clip")
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--reuse", help="tag of an earlier run whose arm boxes to reuse")
    a = ap.parse_args()
    prof = json.load(open(os.path.join(HERE, "profiles", "mosh.json"), encoding="utf-8"))
    out = rf"D:\studio_media\logs\continuity_qa\forearm_eval_{a.tag}.jsonl"
    od = rf"D:\studio_media\tmp\kfqa\forearm_{a.tag}"
    os.makedirs(od, exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {(json.loads(l)["set"], json.loads(l)["id"]) for l in open(out, encoding="utf-8")}
    jobs = []
    sets = a.sets.split(",")
    for k, f in bible_jobs():
        if "bible" in sets: jobs.append(("bible", k, lambda f=f: q.autocrop(Image.open(f).convert("RGB")), None))
        if "dark" in sets: jobs.append(("dark", k, lambda f=f: darken_fur(q.autocrop(Image.open(f).convert("RGB"))), None))
    if "clip" in sets:
        for k, img, bb, vq in clip_jobs():
            x, y, w, h = bb
            jobs.append(("clip", k, lambda img=img, x=x, y=y, w=w, h=h: Image.open(img).convert("RGB").crop((x, y, x + w, y + h)), vq))
    if a.limit: jobs = jobs[:a.limit]
    reuse = {}
    if a.reuse:  # same vision-model boxes as an earlier run: only the code part is re-run (no vision-model calls)
        for l in open(rf"D:\studio_media\logs\continuity_qa\forearm_eval_{a.reuse}.jsonl", encoding="utf-8"):
            r = json.loads(l); reuse[(r["set"], r["id"])] = r
    for s, k, load, vq in jobs:
        if (s, k) in done: continue
        crop = load()
        if a.reuse:
            old = reuse.get((s, k))
            if old is None: continue
            arms = []
            for x in old["arms"]:
                m = fp.measure_arm(crop, x["box"], prof); masks = m.pop("_masks", None)
                arms.append({"which": x["which"], "box": x["box"], "measure": m, "score": fp.score_arm(m), "_masks": masks})
            res = {"result": fp.frame_result(arms), "arms": arms, "vlm": dict(old["vlm_box"], reused_from=a.reuse)}
        else:
            res = fp.check(crop, prof)
        overlay(crop, res, os.path.join(od, f"{s}__{k.replace('|', '__')}".removesuffix(".png")[:150] + ".png"))
        for arm in res["arms"]: arm.pop("_masks", None)
        rec = {"set": s, "id": k, "result": res["result"], "arms": res["arms"], "vlm_box": res["vlm"], "vlm_m_o2a": vq}
        with open(out, "a", encoding="utf-8") as fh: fh.write(json.dumps(rec) + "\n")
        print(s, k[-60:], res["result"], [(x["which"], x["score"].get("step_L"), x["score"].get("dE_fur"), x["score"].get("dE_paw"), x["score"].get("why")) for x in res["arms"]],
              (vq or {}).get("verdict"), flush=True)
    if not a.reuse:
        vlm.unload()


if __name__ == "__main__":
    main()
