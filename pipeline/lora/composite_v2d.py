r"""JAY-168 (Art Director comment ac37b538, 12 Dec 2026, option 2a): v2d = the plain Bible originals cut with the v2c method
(decontaminated colour, 1 px erosion, graded alpha cap, no blur) and placed on a FLAT mid-tone background, rotating 4
desaturated tones of L* 35-55, no contact shadow. The 78 v2c composites are copied byte for byte. NEW folder dataset_v2d.

Why: 39 of the 116 training targets were the untouched originals on the light sheet grey (RGB ~229), so the LoRA kept
learning a light edge on Mosh's dark fur; the v2c retrain cut the rim by a third at epoch 8 and then stalled.

Controls: turn_front__plain and turn_34__plain are the two CONTROL images (image 1 / image 2) in every training pair and
in production keyframes, where they are the grey Bible sheets. They are excluded as targets, so they are copied byte for
byte (re-backgrounding them would only make training controls differ from production controls). Their re-cut versions
are written to v2d_control_recut_preview\ for the contact sheet only.
Captions: the same, minus the trailing "plain grey background" phrase.
Mattes: the BiRefNet mattes in mattes\ (same as v1/v2b/v2c). pose_09_sitting and pose_10_lying never had one (no
composites); they get a new BiRefNet matte with the same model and coverage check, saved to mattes_v2d\.
Nothing in dataset*, mattes\ or any manifest is changed.
Run (musubi venv, BiRefNet needs timm): D:\studio_media\envs\musubi\Scripts\python.exe -I composite_v2d.py --lead mosh
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import composite as c1  # noqa: E402
from composite_v2c import defringe_soft  # noqa: E402
from contact_defringe import rim, q  # noqa: E402

OUT = r'D:\studio_media\lora'
CONTROLS = ('turn_front', 'turn_34')
# desaturated mid tones (CIE Lab, D65) -> sRGB below
TONES_LAB = {'warm_grey': (45, 3, 8), 'cool_grey': (50, -2, -6), 'muted_olive': (45, -7, 15), 'muted_blue': (40, -2, -13)}


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def lab_to_srgb(L, a, b):
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    inv = lambda t: t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787
    X, Y, Z = 0.95047 * inv(fx), 1.0 * inv(fy), 1.08883 * inv(fz)
    rl = 3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z
    gl = -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z
    bl = 0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z
    enc = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return tuple(int(round(255 * min(1, max(0, enc(c))))) for c in (rl, gl, bl))


TONES = {k: lab_to_srgb(*v) for k, v in TONES_LAB.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', default='mosh')
    a = ap.parse_args()
    base = os.path.join(OUT, a.lead)
    mf = os.path.join(base, 'composite_manifest_v2c.json')
    v2c = json.load(open(mf, encoding='utf-8'))
    ds = os.path.join(base, 'dataset_v2d')
    prev = os.path.join(base, 'v2d_control_recut_preview')
    mt2 = os.path.join(base, 'mattes_v2d')
    for p in (ds, prev, mt2):
        if os.path.exists(p):
            sys.exit(f'{p} already exists: not overwriting')
    os.makedirs(ds)
    os.makedirs(prev)
    grey = {it['view']: it['grey_bg_rgb'] for it in v2c['items'] if it['kind'] == 'composite'}
    rec = {k: v2c[k] for k in ('lead', 'trigger', 'source_manifest', 'source_manifest_sha256', 'backgrounds')}
    rec.update({'method': __doc__.strip().splitlines()[0], 'derived_from': mf, 'derived_from_sha256': sha(mf),
                'defringe': v2c['defringe'], 'flat_tones': {k: {'lab': TONES_LAB[k], 'srgb': TONES[k]} for k in TONES},
                'contact_shadow': False, 'items': []})
    model = None
    originals = sorted((it for it in v2c['items'] if it['kind'] == 'original'), key=lambda x: x['view'])
    tone_names = list(TONES)
    ti = 0
    stats = []
    for it in v2c['items']:
        if it['kind'] == 'composite':
            dst = os.path.join(ds, os.path.basename(it['file']))
            shutil.copyfile(it['file'], dst)
            shutil.copyfile(it['file'][:-4] + '.txt', dst[:-4] + '.txt')
            if sha(dst) != it['sha256']:
                sys.exit(f'{dst}: copy checksum differs')
            rec['items'].append({**it, 'file': dst, 'v2c_file': it['file'], 'v2c_sha256': it['sha256']})
        elif it['kind'] == 'no_composite':
            rec['items'].append(it)
    for it in originals:
        view = it['view']
        src_plain = it['file']  # dataset_v2c copy, byte-identical to the Bible original (checked in v2c)
        if sha(src_plain) != it['sha256']:
            sys.exit(f'{src_plain}: checksum differs from the v2c manifest')
        img = Image.open(src_plain).convert('RGB')
        mpath = os.path.join(base, 'mattes', f'{view}.png')
        if os.path.exists(mpath):
            al = Image.open(mpath).convert('L')
            g = grey[view]
            new_matte = None
        else:
            if model is None:
                model = c1.load_birefnet()
                os.makedirs(mt2)
            al = c1.matte(model, img)
            cov, lost, g = c1.coverage(img, al)
            mpath = os.path.join(mt2, f'{view}.png')
            al.save(mpath)
            new_matte = {'solid_lost_px': cov, 'thin_lost_px': lost, 'ok': cov <= c1.SOLID_MAX}
            print(view, 'new matte', new_matte, flush=True)
        tone = tone_names[ti % len(tone_names)]
        ti += 1
        F, a1 = defringe_soft(img, al, g, v2c['defringe']['erode_px'])
        B = np.empty_like(F)
        B[...] = TONES[tone]
        comp = Image.fromarray(np.clip(np.round(F * a1[..., None] + B * (1 - a1[..., None])), 0, 255).astype(np.uint8))
        cap = re.sub(r',\s*plain grey background\s*$', '', it['caption'].strip())
        if 'grey background' in cap or 'white background' in cap:
            sys.exit(f'{view}: caption still names the sheet background: {cap}')
        recut_name = f'{view}__flat_{tone}.png'
        if view in CONTROLS:
            # control image: byte-for-byte original stays in the dataset; re-cut only for the preview sheet
            dst = os.path.join(ds, os.path.basename(src_plain))
            shutil.copyfile(src_plain, dst)
            shutil.copyfile(src_plain[:-4] + '.txt', dst[:-4] + '.txt')
            pv = os.path.join(prev, recut_name)
            comp.save(pv)
            rec['items'].append({**it, 'file': dst, 'role': 'control (byte-for-byte original)', 'v2c_file': src_plain,
                                 'recut_preview': pv, 'recut_preview_sha256': sha(pv), 'tone': tone})
            out_img = pv
        else:
            dst = os.path.join(ds, recut_name)
            comp.save(dst)
            open(dst[:-4] + '.txt', 'w', encoding='utf-8').write(cap)
            rec['items'].append({'view': view, 'kind': 'original_flat', 'tone': tone, 'tone_srgb': TONES[tone], 'file': dst,
                                 'sha256': sha(dst), 'caption': cap, 'source': it['source'], 'matte': mpath,
                                 'grey_bg_rgb': g, 'new_matte': new_matte, 'v2c_file': src_plain, 'v2c_sha256': it['sha256'],
                                 'v1_file': it.get('v1_file')})
            out_img = dst
        m = np.asarray(al) > 127
        s = {'view': view, 'tone': tone, 'rim_plain': rim(img, m), 'rim_v2d': rim(Image.open(out_img).convert('RGB'), m)}
        stats.append(s)
        print(view, tone, 'rim plain', round(s['rim_plain']['mean'], 2), '-> v2d', round(s['rim_v2d']['mean'], 2), flush=True)
    json.dump(rec, open(os.path.join(base, 'composite_manifest_v2d.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    tr = [s for s in stats if s['view'] not in CONTROLS]
    summ = {'n_targets': len(tr), 'rim_plain_mean': round(float(np.mean([s['rim_plain']['mean'] for s in tr])), 3),
            'rim_v2d_mean': round(float(np.mean([s['rim_v2d']['mean'] for s in tr])), 3),
            'rim_plain_share': round(float(np.mean([s['rim_plain']['share_over_5'] for s in tr])), 3),
            'rim_v2d_share': round(float(np.mean([s['rim_v2d']['share_over_5'] for s in tr])), 3), 'tones': TONES}
    json.dump({'lead': a.lead, 'summary': summ, 'items': stats}, open(os.path.join(base, 'stats_v2d.json'), 'w', encoding='utf-8'), indent=1)
    print(summ)


if __name__ == '__main__':
    main()
