r"""JAY-168: build the v2d training folder dataset_v2d_qa (copies only; nothing in dataset_v2d\ is changed or removed).
- composites: byte-identical to v2c, so the v2c composite-QA decision is reused (qa_composites_v2c.json; checksum checked);
- flat originals: the same Continuity QA rule as qa_composites.py, against the plain grey original of the same view
  (check 1 no worse than the plain original, CLIP >= 0.80 or not lower than plain - 0.02);
- EXCLUDE (by eye, 12 Dec 2026): pose_09_sitting flat - the chair is half cut away (BiRefNet keeps chair fragments); the
  plain grey original of that view goes in instead, as in v2c. pose_10_lying flat failed the numeric matte check (924
  solid px) only through its floor shadow along a horizontal pose; clean by eye, kept.
- controls: the byte-for-byte originals turn_front__plain / turn_34__plain.
Run: D:\studio_media\envs\comfy\python.exe -I qa_composites_v2d.py --lead mosh
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_composites as qc  # noqa: E402

q = qc.q
EXCLUDE_FLAT = {'pose_09_sitting': 'chair half cut away by the matte (fragments); plain original used instead'}


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', default='mosh')
    a = ap.parse_args()
    base = os.path.join(qc.ROOT, a.lead)
    out = os.path.join(base, 'dataset_v2d_qa')
    if os.path.exists(out):
        sys.exit(f'{out} already exists: not overwriting')
    man = json.load(open(os.path.join(base, 'composite_manifest_v2d.json'), encoding='utf-8'))
    qv2c = {r['file']: r for r in json.load(open(os.path.join(base, 'qa_composites_v2c.json'), encoding='utf-8'))['items']}
    os.makedirs(out)
    emb = q.Embedder()
    prof = json.load(open(os.path.join(qc.QA, 'profiles', f'{a.lead}.json'), encoding='utf-8'))
    if not prof['status'].startswith('v1.0'):
        sys.exit('profile is not v1.0')
    _, R = q.reference_embeddings(emb, prof)
    from PIL import Image

    def score(path, matte):
        crop = qc.box_crop(Image.open(path).convert('RGB'), matte)
        e = {k: v[0] for k, v in emb.embed([crop]).items()}
        c1, c3 = q.check1(crop, prof), q.check3(e, R, prof)
        return {'check1': c1['result'], 'dE76': c1.get('dE76'), 'check3': c3['result'], 'clip': c3['max_similarity'][qc.CLIP]}

    def copy(f, name=None):
        for ext in ('.png', '.txt'):
            shutil.copyfile(f[:-4] + ext, os.path.join(out, (name or os.path.basename(f))[:-4] + ext))

    res = []
    for it in man['items']:
        k = it['kind']
        if k == 'composite':
            r = qv2c[it['v2c_file']]
            if sha(it['file']) != it['v2c_sha256']:
                sys.exit(f"{it['file']}: not byte-identical to v2c")
            keep, why, s = r['kept'], 'v2c decision reused: ' + r['reason'], {x: r[x] for x in ('check1', 'dE76', 'check3', 'clip')}
            if keep:
                copy(it['file'])
        elif k == 'original':  # the two controls
            copy(it['file'])
            keep, why, s = True, 'control (byte-for-byte original)', {}
        elif k == 'original_flat':
            plain = it['v2c_file']
            if it['view'] in EXCLUDE_FLAT:
                copy(plain)
                keep, why, s = False, 'EXCLUDED: ' + EXCLUDE_FLAT[it['view']], {}
                res.append(dict(view=it['view'], kind='original_plain_fallback', file=plain, kept=True, reason='fallback for excluded flat view'))
            else:
                s, o = score(it['file'], it['matte']), score(plain, it['matte'])
                bad1 = s['check1'] == 'FAIL' and o['check1'] != 'FAIL'
                bad3 = s['clip'] < 0.80 and s['clip'] < o['clip'] - 0.02
                keep = not (bad1 or bad3)
                why = 'pass' if keep else ('check1 worse than plain original' if bad1 else 'identity below 0.80 and below plain original')
                s = {**s, 'plain_check1': o['check1'], 'plain_dE76': o['dE76'], 'plain_clip': o['clip']}
                if keep:
                    copy(it['file'])
                else:
                    copy(plain)
                    res.append(dict(view=it['view'], kind='original_plain_fallback', file=plain, kept=True, reason='fallback for dropped flat view'))
        else:
            continue
        res.append(dict(view=it['view'], kind=k, background=it.get('background') or it.get('tone'), file=it['file'], kept=keep, reason=why, **s))
        print(it['view'], k, it.get('background') or it.get('tone'), 'KEEP' if keep else 'DROP', why, s, flush=True)
    files = sorted(f for f in os.listdir(out) if f.endswith('.png'))
    json.dump({'lead': a.lead, 'profile_status': prof['status'], 'rule': __doc__.strip().splitlines()[0], 'items': res,
               'training_folder': out, 'files': {f: sha(os.path.join(out, f)) for f in files}},
              open(os.path.join(base, 'qa_composites_v2d.json'), 'w', encoding='utf-8'), indent=1)
    print(a.lead, 'images in dataset_v2d_qa:', len(files), flush=True)


if __name__ == '__main__':
    main()
