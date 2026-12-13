r"""Creative-pass helper kit (JAY-16, 1 Dec 2026). Plain Python, no Krita plugin: nothing is installed into Krita.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 cp_kit.py prep  <hollis|mosh>
    D:\studio_media\envs\comfy\python.exe -I -X utf8 cp_kit.py check <hollis|mosh> <file.ora|file.png>
    D:\studio_media\envs\comfy\python.exe -I -X utf8 cp_kit.py log   <hollis|mosh> --view V --source S --master M --changes "..." --minutes N --name "Name" [--tool "Krita 5.3"]

Why this exists. The user asked whether Krita's Python scripting could do the creative pass. The documentation says it can create and
edit layers, read and write pixel data, export, and run as plugins, but it cannot run without the Krita window, and a script that
paints or filters the AI image is machine work, not human authorship. So the DRAWING stays with a person. This kit removes the
busywork around it, and it runs outside Krita so it needs no plugin and works with any Krita version.

prep    builds, in characters/<lead>/creative_pass/:
          kra/START_<lead>_<view>.ora   one starter file per source view: the AI source as the bottom layer (do not paint on it) and empty,
                                        named redraw layers above it. OpenRaster (.ora) is a layered format Krita opens; save your work as .kra.
          <lead>_locked_palette.gpl     the locked colours as a GIMP palette Krita can import into its Palette docker.
          KRITA_QUICKSTART.txt          the click path, in plain words.
check   reads a layered .ora (File > Export > OpenRaster in Krita) or a flat .png and reports facts a reviewer can use as evidence:
          is the AI source layer untouched, how many pixels each redraw layer holds, how much of the figure differs from the AI source, and
          how far the painted colours are from the locked palette. It judges nothing about artistic quality.
log     appends one row to creative_pass_log.csv and records SHA-256 of the files named, so the record is complete and checkable.
"""
import argparse
import csv
import glob
import hashlib
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import numpy as np
from PIL import Image

sys.path.insert(0, r"D:\youtube_channel\characters\tools")
import palette_check as pc  # noqa: E402  (Lab conversion)

ROOT = r"D:\youtube_channel\characters"
REDRAW = {
    "front": ["FACE redraw", "HANDS and FEET redraw", "TAIL redraw", "OUTFIT tidy"],
    "three_quarter": ["FACE redraw", "HANDS and FEET redraw", "TAIL redraw", "OUTFIT tidy"],
    "side": ["FACE redraw", "HANDS and FEET redraw", "TAIL redraw", "OUTFIT tidy"],
    "back": ["HANDS and FEET redraw", "TAIL redraw", "OUTFIT tidy"],
    "face_closeup": ["FACE redraw"],
    "hands": ["HANDS and FEET redraw"],
}
AI_NAME = "AI SOURCE (locked: do not paint here)"
GUIDE_NAME = "NOTES and GUIDES (delete before the final export)"

QUICKSTART = """KRITA QUICKSTART: {who} creative pass
====================================
Krita is free and open source (krita.org). Installing it is your choice; the studio has not installed it for you.
The Krita Python scripting that exists inside Krita is NOT needed for any of this.

ONE-TIME SETUP
 1. Install Krita (the current stable release is the 5.3 line, or 6.0).
 2. Import the locked colours: open the Palette docker, click the icon at its bottom-left, choose "import resources", pick
      {gpl}
    Now the locked colours are one click away, so you never guess a colour.

FOR EACH VIEW  (start with front, then face_closeup, hands, three_quarter, side, back)
 1. File > Open: kra\\START_{lead}_<view>.ora . You will see the AI image at the bottom and empty layers above it.
 2. Lock the bottom layer ("AI SOURCE") with its padlock. Lower its opacity to about 40 percent so your own strokes show.
 3. Paint on the named layer above (FACE, HANDS and FEET, TAIL, OUTFIT). Make real choices of shape and spacing: a straight trace or one
    filter does not count as your creative work. The target for each job is in the Bible, section 2 (design lock).
 4. File > Save As: kra\\YYYYMMDD_<view>_v1.kra  (keep the layers).
 5. File > Export: masters\\YYYYMMDD_<view>_master.png (final flat image), and also kra\\YYYYMMDD_<view>_v1.ora (layers) if you want the
    automatic facts report below.
 6. Evidence: a screen recording, or screenshots with the clock visible, into evidence\\ .

THEN ASK FOR THE FACTS REPORT (optional, quick; I or you can run it)
    D:\\studio_media\\envs\\comfy\\python.exe -I -X utf8 D:\\youtube_channel\\characters\\tools\\cp_kit.py check {lead} <the .ora or .png>
It prints whether the AI source layer is untouched, how much of the figure you painted, and how close your colours are to the locked
palette. It writes evidence\\<name>_check.json.

LOG IT (one row per view; the sign-off line goes at the end of the log)
    D:\\studio_media\\envs\\comfy\\python.exe -I -X utf8 D:\\youtube_channel\\characters\\tools\\cp_kit.py log {lead} --view front ^
        --source {lead}_front_AI.png --master masters\\<your master>.png --changes "what you changed and why" --minutes 90 --name "Your name"

Rules while you work: keep the design (palette, proportions, outfit are locked; ask first if you want a change). No other AI tools: no
generative fill, no AI upscale. Never copy or trace another character. Never edit a file in sources\\ or sheets\\.
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def png_bytes(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def write_ora(path, layers, size):
    """layers: list of (name, PIL RGBA image), TOP first. Writes an OpenRaster file (mimetype stored first, as the spec requires)."""
    w, h = size
    stack = ET.Element("image", {"version": "0.0.3", "w": str(w), "h": str(h), "xres": "72", "yres": "72"})
    st = ET.SubElement(stack, "stack")
    comp = Image.new("RGBA", size, (0, 0, 0, 0))
    entries = []
    for i, (name, im) in enumerate(layers):
        src = "data/layer%02d.png" % (len(layers) - i)
        attrs = {"name": name, "src": src, "x": "0", "y": "0", "opacity": "1.0", "visibility": "visible", "composite-op": "svg:src-over"}
        if name.startswith("AI SOURCE"):
            attrs["edit-locked"] = "true"
        ET.SubElement(st, "layer", attrs)
        entries.append((src, png_bytes(im)))
    for name, im in reversed(layers):
        comp = Image.alpha_composite(comp, im)
    thumb = comp.copy()
    thumb.thumbnail((256, 256))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "image/openraster", compress_type=zipfile.ZIP_STORED)
        z.writestr("stack.xml", '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(stack, encoding="unicode"), compress_type=zipfile.ZIP_DEFLATED)
        for src, data in entries:
            z.writestr(src, data, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("mergedimage.png", png_bytes(comp), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("Thumbnails/thumbnail.png", png_bytes(thumb), compress_type=zipfile.ZIP_DEFLATED)


def read_ora(path):
    """Returns (size, [(name, RGBA image on the full canvas, visible)], TOP first)."""
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read("stack.xml"))
    w, h = int(root.get("w")), int(root.get("h"))
    out = []
    for el in root.iter("layer"):
        if el.get("src") is None:
            continue
        im = Image.open(io.BytesIO(z.read(el.get("src")))).convert("RGBA")
        cv = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cv.paste(im, (int(float(el.get("x", 0))), int(float(el.get("y", 0)))))
        op = float(el.get("opacity", 1.0))
        if op < 1.0:
            a = np.asarray(cv).copy()
            a[..., 3] = (a[..., 3] * op).astype(np.uint8)
            cv = Image.fromarray(a, "RGBA")
        out.append((el.get("name", "?"), cv, el.get("visibility", "visible") != "hidden"))
    return (w, h), out


def palette_entries(who):
    pal = json.load(open(rf"{ROOT}\{who}\palette.json", encoding="utf-8"))
    ents = []
    for c in pal["colours"]:
        ents.append((c["name"], c["hex"], c.get("role", "")))
        if c.get("shade"):
            ents.append((c["name"] + " (shade)", c["shade"], "derived by lighting"))
    for c in pal.get("accents", []):
        ents.append((c["name"] + " (accent)", c["hex"], c.get("role", "")))
    return ents


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lab_of_rgb255(a):
    return pc.lab(np.asarray(a, dtype=np.float64)[None, ...] / 255.0 if np.ndim(a) == 2 else (np.asarray(a, dtype=np.float64) / 255.0)).reshape(-1, 3)


def cmd_prep(who):
    CP = rf"{ROOT}\{who}\creative_pass"
    os.makedirs(rf"{CP}\kra", exist_ok=True)
    made = []
    for src in sorted(glob.glob(rf"{CP}\sources\{who}_*_AI.png")):
        view = re.match(rf"{who}_(.*)_AI\.png", os.path.basename(src)).group(1)
        if view not in REDRAW:
            continue
        ai = Image.open(src).convert("RGBA")
        empty = Image.new("RGBA", ai.size, (0, 0, 0, 0))
        layers = [(GUIDE_NAME, empty)] + [(n, empty) for n in reversed(REDRAW[view])] + [(AI_NAME, ai)]
        out = rf"{CP}\kra\START_{who}_{view}.ora"
        if os.path.exists(out):
            print("exists, kept:", out)
            continue
        write_ora(out, layers, ai.size)
        made.append(out)
    gpl = rf"{CP}\{who}_locked_palette.gpl"
    with open(gpl, "w", encoding="ascii", newline="\n") as f:
        f.write(f"GIMP Palette\nName: {who.capitalize()} locked palette (Character Bible draft)\nColumns: 2\n#\n")
        for name, hx, role in palette_entries(who):
            r, g, b = hex_rgb(hx)
            f.write(f"{r:3d} {g:3d} {b:3d} {name} {hx}\n")
    open(rf"{CP}\KRITA_QUICKSTART.txt", "w", encoding="utf-8").write(QUICKSTART.format(who=who.capitalize(), lead=who, gpl=gpl))
    print(f"{who}: {len(made)} starter files in {CP}\\kra, palette {gpl}")
    for m in made:
        print("  ", os.path.basename(m))


def cmd_check(who, path, out_dir=None):
    CP = rf"{ROOT}\{who}\creative_pass"
    pals = palette_entries(who)
    pal_lab = lab_of_rgb255(np.array([hex_rgb(h) for _, h, _ in pals], dtype=np.float64))
    report = {"file": os.path.abspath(path), "sha256": sha(path), "checked_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if path.lower().endswith(".ora"):
        size, layers = read_ora(path)
        names = [n for n, _, _ in layers]
        ai = [(n, im) for n, im, _ in layers if n.startswith("AI SOURCE")]
        if not ai:
            sys.exit("no layer named 'AI SOURCE ...' in this file: was it renamed or deleted?")
        ai_im = ai[0][1]
        human = [(n, im) for n, im, vis in layers if not n.startswith("AI SOURCE") and not n.startswith("NOTES") and vis]
        report["layers"] = names
        # 1. is the AI source layer untouched? compare with the copy in sources/
        srcs = glob.glob(rf"{CP}\sources\{who}_*_AI.png")
        best = None
        for s in srcs:
            si = Image.open(s).convert("RGBA")
            if si.size != ai_im.size:
                continue
            d = np.abs(np.asarray(si, dtype=np.int16) - np.asarray(ai_im, dtype=np.int16)).max()
            if best is None or d < best[1]:
                best = (os.path.basename(s), int(d))
        report["ai_source_layer_matches"] = best[0] if best else None
        report["ai_source_layer_max_pixel_difference"] = best[1] if best else None
        report["ai_source_layer_untouched"] = bool(best and best[1] <= 2)
        # 2. what the redraw layers hold
        comp = ai_im.copy()
        hp = np.zeros((size[1], size[0]), bool)
        rows = []
        for n, im in reversed(human):
            a = np.asarray(im)[..., 3]
            m = a > 16
            hp |= m
            comp = Image.alpha_composite(comp, im)
            if m.any():
                ys, xs = np.where(m)
                bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
            else:
                bb = None
            rows.append({"layer": n, "painted_pixels": int(m.sum()), "share_of_canvas_percent": round(100.0 * m.mean(), 2), "bbox": bb})
        report["redraw_layers"] = rows
        # 3. how much of the figure differs from the AI source
        ai_rgb = np.asarray(ai_im.convert("RGB"), dtype=np.float64) / 255.0
        co_rgb = np.asarray(comp.convert("RGB"), dtype=np.float64) / 255.0
        d = np.sqrt(((pc.lab(ai_rgb).transpose(1, 2, 0) - pc.lab(co_rgb).transpose(1, 2, 0)) ** 2).sum(-1))
        border = np.median(ai_rgb[:40, :80].reshape(-1, 3), axis=0)
        fig = np.sqrt(((ai_rgb - border) ** 2).sum(-1)) > 0.06  # figure = pixels that differ from the flat background
        report["figure_pixels"] = int(fig.sum())
        report["figure_pixels_changed_percent"] = round(100.0 * float(((d > 6) & fig).sum()) / max(1, int(fig.sum())), 2)
        pixels = np.asarray(comp.convert("RGB"), dtype=np.float64)[hp]
    else:
        im = Image.open(path).convert("RGB")
        pixels = np.asarray(im, dtype=np.float64).reshape(-1, 3)
        report["note"] = "flat image: only the palette distance can be reported; export a layered .ora to see layer facts"
    # 4. palette distance of painted pixels (informational)
    if len(pixels):
        q = (np.asarray(pixels) // 16).astype(int)
        keys, inv, cnt = np.unique(q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2], return_inverse=True, return_counts=True)
        order = np.argsort(-cnt)[:8]
        top = []
        for k in order:
            m = inv == k
            rgb = np.median(np.asarray(pixels)[m], axis=0)
            lab = lab_of_rgb255(rgb[None, :])[0]
            dd = np.sqrt(((pal_lab - lab) ** 2).sum(-1))
            j = int(dd.argmin())
            top.append({"colour": "#%02X%02X%02X" % tuple(int(x) for x in rgb), "share_percent": round(100.0 * cnt[k] / len(pixels), 1), "nearest_locked": pals[j][0], "dE": round(float(dd[j]), 1)})
        report["painted_colours"] = top
    ev = out_dir or rf"{CP}\evidence"
    os.makedirs(ev, exist_ok=True)
    out = rf"{ev}\{os.path.splitext(os.path.basename(path))[0]}_check.json"
    json.dump(report, open(out, "w", encoding="utf-8"), indent=1)
    print(json.dumps(report, indent=1))
    print("written:", out)


def cmd_log(a):
    CP = rf"{ROOT}\{a.who}\creative_pass"
    log = rf"{CP}\creative_pass_log.csv"

    def resolve(p, folder):
        if os.path.isabs(p):
            return p
        for base in (CP, rf"{CP}\{folder}"):
            if os.path.exists(rf"{base}\{p}"):
                return rf"{base}\{p}"
        return None

    master = resolve(a.master, "masters")
    source = resolve(a.source, "sources")
    if not master or not source:
        sys.exit(f"file not found: master={master} source={source}")
    hs, hm = sha(source), sha(master)
    new = not os.path.exists(log)
    with open(log, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "view", "source file (AI)", "master file", "what you changed and why", "tool", "minutes", "your name"])
        w.writerow([datetime.now().strftime("%Y-%m-%d"), a.view, os.path.basename(source), os.path.basename(master), a.changes, a.tool, a.minutes, a.name])
    with open(rf"{CP}\SHA256_work.txt", "a", encoding="utf-8") as f:
        f.write(f"{hs}  sources/{os.path.basename(source)}\n{hm}  masters/{os.path.basename(master)}  ({a.view}, logged {datetime.now().strftime('%Y-%m-%d %H:%M')})\n")
    print("logged:", a.view, os.path.basename(master), hm[:12])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("prep"); p1.add_argument("who", choices=["hollis", "mosh"])
    p2 = sub.add_parser("check"); p2.add_argument("who", choices=["hollis", "mosh"]); p2.add_argument("file"); p2.add_argument("--out-dir", default=None, help="where to write the JSON report (default: creative_pass/evidence)")
    p3 = sub.add_parser("log"); p3.add_argument("who", choices=["hollis", "mosh"])
    for k in ("view", "source", "master", "changes", "name"):
        p3.add_argument("--" + k, required=True)
    p3.add_argument("--minutes", required=True)
    p3.add_argument("--tool", default="Krita")
    a = ap.parse_args()
    if a.cmd == "prep":
        cmd_prep(a.who)
    elif a.cmd == "check":
        cmd_check(a.who, a.file, a.out_dir)
    else:
        cmd_log(a)


if __name__ == "__main__":
    main()
