r"""JAY-79 keyframes, step 2 of 3 ("place"): matte each lead's performance render (e05_perf.py) and composite it into the locked
plate at the world scale of shot list 3 (H = Hollis's height; Mosh 0.70 H), then put the plate's foreground occluders back on top.

Scale: each plate has a measured perspective (PLATES): the horizon y (where the floor and ceiling lines meet) and one reference
(floor y, H in px) taken from a known height in the set (end wall 1.55 H, door opening 1.25 H, counter 0.55 H). A figure standing
with its feet at y has H(y) = ref_H * (y - horizon) / (ref_y - horizon) px; Hollis = 1.00 H, Mosh = 0.70 H (ear tip to sole).
The performance render is full figure (ear tips to feet), so its matte box height is the figure height. Poses that are not upright
(kneeling, crouching, sitting, flattened) give a per-placement 'pose_h' = matte box height as a share of standing height.
Matte: BiRefNet (D:\studio_media\models\birefnet, licence row in licence_register.csv) + the JAY-168 v2c de-fringe (decontaminated
colour from the plain background, 1 px erosion). Contact shadow: soft ellipse under the feet (composite.shadow), multiplied in.
Occluders: polygons on the plate (e.g. BATH-1 basin and shelf) pasted back over the figures.
Writes D:\studio_media\output\jay79_place\<KF>\<KF>_<tag>.png + .json (sources, sha256, every parameter). Nothing is overwritten.
usage (musubi env): python.exe -I e05_place.py --kf K03a --perf hollis=<png> [--perf mosh=<png>] [--tag a] [--plate-override X]
"""
import argparse, hashlib, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'lora'))
SETS = r'D:\studio_media\sets'
OUT = r'D:\studio_media\output\jay79_place'
REL_H = {'hollis': 1.00, 'mosh': 0.70}

# plate: horizon y, reference floor y, H in px at that floor y (native 928x1664 reference), how it was measured
PLATES = {
    'HALL-1': {'horizon': 788, 'ref_y': 1045, 'ref_H': 403, 'how': 'end wall ceiling 415 to floor 1045 = 1.55 H; floor/ceiling lines meet at y 788'},
    'HALL-2': {'horizon': 730, 'ref_y': 1015, 'ref_H': 416, 'how': 'LIV doorway 495-1015 = 1.25 H; floor/ceiling lines meet at y 730; check: bathroom opening 1.20 H x 0.545 H at the threshold'},
    'BATH-1': {'horizon': 580, 'ref_y': 1150, 'ref_H': 670, 'how': 'back wall ceiling 95 to floor 1150 = 1.55 H (H 680) and door 320-1145 = 1.25 H (H 660); camera 0.85 H'},
    'KIT-1': {'horizon': None, 'ref_y': 1580, 'ref_H': 980, 'how': 'counter front edge 1040 to floor 1580 = 0.55 H; high angle, one depth only'},
}
OCCLUDERS = {
    'BATH-1': [[(0, 1316), (170, 1312), (400, 1300), (760, 1312), (928, 1316), (928, 1664), (0, 1664)]],   # basin rim down: basin + shelf
}
# kf: list of placements: lead, foot x, foot y (may be below the frame), optional 'H' override, 'pose_h', 'flip', 'shadow'
PLACE = {
    'K03a': {'plate': 'BATH-1', 'leads': [{'lead': 'hollis', 'x': 430, 'y': 1855, 'H': 1500, 'shadow': False}]},
    'K08a': {'plate': 'KIT-1', 'leads': [{'lead': 'mosh', 'x': 790, 'y': 1640, 'H': 1250}]},   # nearer than the counter face: chest at counter top; pipe kept clear
    'K01': {'plate': 'HALL-2', 'leads': [{'lead': 'mosh', 'x': 330, 'y': 1515}, {'lead': 'hollis', 'x': 600, 'y': 1515}]},
}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def H_at(plate, y):
    P = PLATES[plate]
    if P['horizon'] is None:
        return P['ref_H']
    return P['ref_H'] * (y - P['horizon']) / (P['ref_y'] - P['horizon'])


def cut(model, path):
    import composite as c1
    from composite_v2c import defringe_soft
    img = Image.open(path).convert('RGB')
    a = c1.matte(model, img)
    arr = np.asarray(img)
    border = np.concatenate([arr[:6].reshape(-1, 3), arr[-6:].reshape(-1, 3), arr[:, :6].reshape(-1, 3), arr[:, -6:].reshape(-1, 3)])
    grey = np.median(border, 0)
    F, a1 = defringe_soft(img, a, np.broadcast_to(grey, arr.shape), 1)
    rgba = np.dstack([np.clip(F, 0, 255).astype(np.uint8), (np.clip(a1, 0, 1) * 255).astype(np.uint8)])
    im = Image.fromarray(rgba, 'RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    return im.crop(box), box, [int(v) for v in grey]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kf', required=True); ap.add_argument('--perf', action='append', required=True, help='lead=path')
    ap.add_argument('--tag', default='a'); ap.add_argument('--plate-override', default='')
    a = ap.parse_args()
    spec = PLACE[a.kf]; plate = a.plate_override or spec['plate']
    lock = json.load(open(os.path.join(SETS, 'plates.json'), encoding='utf-8'))[plate]
    if sha(lock['ref_path']) != lock['ref_sha256']:
        raise SystemExit('plate reference sha256 mismatch')
    perf = dict(s.split('=', 1) for s in a.perf)
    import composite as c1
    model = c1.load_birefnet()
    bg = Image.open(lock['ref_path']).convert('RGB'); W, Hh = bg.size
    comp = bg.copy(); rec = {'kf': a.kf, 'plate': plate, 'plate_ref_sha256': lock['ref_sha256'], 'perspective': PLATES.get(spec['plate']), 'leads': []}
    for pl in spec['leads']:
        lead = pl['lead']; src = perf[lead]
        fig, box, grey = cut(model, src)
        Hpx = pl.get('H') or H_at(spec['plate'], pl['y'])
        target_h = Hpx * REL_H[lead] * pl.get('pose_h', 1.0)
        s = target_h / fig.height
        fig = fig.resize((max(1, round(fig.width * s)), max(1, round(fig.height * s))), Image.LANCZOS)
        if pl.get('flip'):
            fig = fig.transpose(Image.FLIP_LEFT_RIGHT)
        x0, y0 = round(pl['x'] - fig.width / 2), round(pl['y'] - fig.height)
        if pl.get('shadow', True):
            sh_full = Image.new('L', (W, Hh), 0)
            alpha_full = Image.new('L', (W, Hh), 0); alpha_full.paste(fig.getchannel('A'), (x0, y0))
            sh = c1.shadow((W, Hh), alpha_full)
            dark = Image.new('RGB', (W, Hh), (60, 50, 45))
            comp = Image.composite(Image.blend(comp, ImageChops.multiply(comp, dark), 0.6), comp, sh)
        comp.paste(fig, (x0, y0), fig)
        rec['leads'].append({'lead': lead, 'perf': src, 'perf_sha256': sha(src), 'matte_box': list(box), 'plain_bg_rgb': grey,
                             'H_px_at_foot': round(Hpx, 1), 'figure_h_px': fig.height, 'scale': round(s, 4), 'paste_xy': [x0, y0], **pl})
    for poly in OCCLUDERS.get(spec['plate'], []):
        m = Image.new('L', (W, Hh), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        comp = Image.composite(bg, comp, m)
    rec['occluders'] = OCCLUDERS.get(spec['plate'], [])
    os.makedirs(os.path.join(OUT, a.kf), exist_ok=True)
    out = os.path.join(OUT, a.kf, f'{a.kf}_{a.tag}.png')
    if os.path.exists(out):
        raise SystemExit(f'{out} exists; use another --tag')
    comp.save(out); rec['out'] = out; rec['out_sha256'] = sha(out)
    json.dump(rec, open(out[:-4] + '.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps({'out': out, 'leads': [(l['lead'], l['figure_h_px']) for l in rec['leads']]}))


if __name__ == '__main__':
    main()
