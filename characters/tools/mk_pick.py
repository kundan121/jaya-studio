r"""Candidate contact sheets for choosing the best take per model-sheet view (JAY-16), and a 'choose' command.
    D:\studio_media\envs\comfy\python.exe -I mk_pick.py sheet  <hollis|mosh> <turn|expr|pose|mouth|hands|all> [--rr] [--per 6]
    D:\studio_media\envs\comfy\python.exe -I mk_pick.py choose <hollis|mosh> view=id [view=id ...] [--note "why"]
    D:\studio_media\envs\comfy\python.exe -I mk_pick.py show   <hollis|mosh>          (what is selected, what is missing)

sheet : one row per view, one tile per candidate, labelled  <id> dE_lit/dh  (red = off-spec by palette_check v2).
        Candidate ids: p1 = pass-1 take, a b c ... = pass-2 (__v2) takes in time order, r1 r2 r3 = re-roll takes
        (hidden unless --rr, because the hex-quoted re-rolls were mostly off-model), n1 n2 ... = palette-normalised (__pn).
        Writes <lead>/review/pick_<group>_<n>.jpg and <lead>/review/candidates.json (id -> file for every view).
choose: records view=id in <lead>/sheets/selected.json (file names, not ids) and appends the reason to selected_notes.jsonl.
        An id may also be a file name inside sheets/. Nothing is deleted or overwritten.
"""
import argparse
import glob
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import mk_sheets as ms  # noqa: E402
import palette_check as pc  # noqa: E402

ROOT = r"D:\youtube_channel\characters"
FN = re.compile(r"^(?P<who>[a-z]+)_(?P<tag>.+)_s(?P<seed>\d+)\.png$")
GROUPS = {"turn": [k for k, _ in ms.TURN], "expr": ms.EXPR, "pose": ms.POSE, "mouth": ms.MOUTH, "hands": ["hands"]}


def candidates(who, view, rr=False):
    D = rf"{ROOT}\{who}\sheets"
    out, files = {}, {}
    for f in sorted(glob.glob(rf"{D}\{who}_{view}_s*.png")) + sorted(glob.glob(rf"{D}\{who}_{view}__*_s*.png")):
        m = FN.match(os.path.basename(f))
        if not m or m.group("tag").split("__")[0] != view:
            continue
        files[f] = m.group("tag")
    order = sorted(files, key=lambda p: os.path.getmtime(p))
    letters = iter("abcdefghijklmnopqrstuvwxyz")
    counters = {"rr": 0, "pn": 0}
    for p in order:
        tag = files[p]
        suf = tag.split("__", 1)[1] if "__" in tag else ""
        if not suf:
            out["p1"] = p
        elif suf.startswith("rr"):
            if rr:
                counters["rr"] += 1
                out[f"r{counters['rr']}"] = p
        elif suf.startswith("v2"):
            out[next(letters)] = p
    for p in sorted(glob.glob(rf"{D}\{who}_{view}*__pn.png")):
        counters["pn"] += 1
        out[f"n{counters['pn']}"] = p
    return out


def sheet(who, group, rr, per):
    spec = pc.MASKS[who]
    pick = glob.glob(rf"{ROOT}\{who}\approved_pick\*.png")[0]
    ref = pc.garment_stats(pick, spec)
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 22)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)
    os.makedirs(rf"{ROOT}\{who}\review", exist_ok=True)
    cpath = rf"{ROOT}\{who}\review\candidates.json"
    allc = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    groups = list(GROUPS) if group == "all" else [group]
    for g in groups:
        views = GROUPS[g]
        cell = {"turn": (300, 460), "expr": (270, 270), "pose": (230, 300), "mouth": (270, 270), "hands": (420, 420)}[g]
        per_g = 2 if g == "turn" else per
        for ci in range(0, len(views), per_g):
            chunk = views[ci : ci + per_g]
            rows = []
            for v in chunk:
                cands = candidates(who, v, rr)
                allc[v] = {k: os.path.basename(p) for k, p in candidates(who, v, True).items()}
                rows.append((v, cands))
            ncol = max(1, max(len(c) for _, c in rows))
            LW = 190
            W = LW + ncol * (cell[0] + 8)
            H = len(rows) * (cell[1] + 40)
            cv = Image.new("RGB", (W, H), "white")
            d = ImageDraw.Draw(cv)
            for r, (v, cands) in enumerate(rows):
                y = r * (cell[1] + 40)
                d.text((6, y + 6), v.replace("expr_", "").replace("pose_", "").replace("mouth_", "m_").replace("turn_", ""), font=fb, fill=(20, 20, 20))
                for c, (cid, p) in enumerate(cands.items()):
                    im = Image.open(p).convert("RGB")
                    im.thumbnail(cell)
                    x = LW + c * (cell[0] + 8)
                    cv.paste(im, (x, y))
                    cmp_ = pc.compare(pc.garment_stats(p, spec), ref)
                    bad = bool(pc.verdict(cmp_)) if cmp_ else False
                    lab = f"{cid}  " + (f"dE {cmp_['dE_lit']:.0f} / {cmp_['dh']:+.0f}" if cmp_ else "no garment")
                    d.text((x + 2, y + cell[1] + 4), lab, font=f, fill=(190, 40, 30) if bad else (30, 110, 50))
            out = rf"{ROOT}\{who}\review\pick_{g}_{ci // per_g + 1}.jpg"
            cv.save(out, quality=84)
            print("wrote", out, cv.size, [v for v, _ in rows])
    json.dump(allc, open(cpath, "w", encoding="utf-8"), indent=1)


def choose(who, pairs, note):
    cpath = rf"{ROOT}\{who}\review\candidates.json"
    allc = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    spath = rf"{ROOT}\{who}\sheets\selected.json"
    sel = json.load(open(spath, encoding="utf-8")) if os.path.exists(spath) else {}
    for pr in pairs:
        view, cid = pr.split("=", 1)
        fn = allc.get(view, {}).get(cid) or (cid if os.path.exists(rf"{ROOT}\{who}\sheets\{cid}") else None)
        if not fn:
            sys.exit(f"unknown candidate {cid} for {view}; known: {allc.get(view)}")
        sel[view] = fn
        with open(rf"{ROOT}\{who}\sheets\selected_notes.jsonl", "a", encoding="utf-8") as lg:
            lg.write(json.dumps(dict(view=view, id=cid, file=fn, note=note)) + "\n")
        print(f"{view} -> {fn}")
    json.dump(sel, open(spath, "w", encoding="utf-8"), indent=1)


def show(who):
    spath = rf"{ROOT}\{who}\sheets\selected.json"
    sel = json.load(open(spath, encoding="utf-8")) if os.path.exists(spath) else {}
    need = [v for g in GROUPS.values() for v in g]
    print(f"{who}: {sum(v in sel for v in need)} of {len(need)} views selected")
    print("missing:", [v for v in need if v not in sel])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sheet", "choose", "show"])
    ap.add_argument("who", choices=pc.MASKS)
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--rr", action="store_true")
    ap.add_argument("--per", type=int, default=6)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    if a.cmd == "sheet":
        sheet(a.who, a.rest[0] if a.rest else "all", a.rr, a.per)
    elif a.cmd == "choose":
        choose(a.who, a.rest, a.note)
    else:
        show(a.who)
