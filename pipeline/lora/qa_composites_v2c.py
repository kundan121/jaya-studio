r"""JAY-168: the same Continuity QA rule as qa_composites.py (check 1 no worse than the original, CLIP >= 0.80 or not
lower than original - 0.02), applied to the de-fringed set dataset_<suffix>. Originals are always kept.
Writes D:\studio_media\lora\<lead>\dataset_<suffix>_qa\ (kept images + captions) and qa_composites_<suffix>.json.
Nothing in dataset_qa\ or qa_composites.json is changed.
Run: D:\studio_media\envs\comfy\python.exe -I qa_composites_v2c.py --lead mosh --suffix v2c
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_composites as qc  # noqa: E402  (box_crop, CLIP name, qa_lib import)

q = qc.q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', default='mosh')
    ap.add_argument('--suffix', default='v2c')
    a = ap.parse_args()
    base = os.path.join(qc.ROOT, a.lead)
    out = os.path.join(base, f'dataset_{a.suffix}_qa')
    if os.path.exists(out):
        sys.exit(f'{out} already exists: not overwriting')
    os.makedirs(out)
    emb = q.Embedder()
    prof = json.load(open(os.path.join(qc.QA, 'profiles', f'{a.lead}.json'), encoding='utf-8'))
    if not prof['status'].startswith('v1.0'):
        sys.exit('profile is not v1.0')
    _, R = q.reference_embeddings(emb, prof)
    man = json.load(open(os.path.join(base, f'composite_manifest_{a.suffix}.json'), encoding='utf-8'))
    mattes = os.path.join(base, 'mattes')
    from PIL import Image

    def score(path, view):
        crop = qc.box_crop(Image.open(path).convert('RGB'), os.path.join(mattes, f'{view}.png'))
        e = {k: v[0] for k, v in emb.embed([crop]).items()}
        c1, c3 = q.check1(crop, prof), q.check3(e, R, prof)
        return {'check1': c1['result'], 'dE76': c1.get('dE76'), 'check3': c3['result'], 'clip': c3['max_similarity'][qc.CLIP]}

    orig, res = {}, []
    for it in man['items']:
        if it['kind'] == 'original':
            orig[it['view']] = s = score(it['file'], it['view'])
            keep, why = True, 'original'
        elif it['kind'] == 'composite':
            s, o = score(it['file'], it['view']), orig[it['view']]
            bad1 = s['check1'] == 'FAIL' and o['check1'] != 'FAIL'
            bad3 = s['clip'] < 0.80 and s['clip'] < o['clip'] - 0.02
            keep = not (bad1 or bad3)
            why = 'pass' if keep else ('check1 worse than original' if bad1 else 'identity below 0.80 and below original')
        else:
            continue
        if keep:
            for ext in ('.png', '.txt'):
                shutil.copyfile(it['file'][:-4] + ext, os.path.join(out, os.path.basename(it['file'])[:-4] + ext))
        res.append(dict(view=it['view'], kind=it['kind'], background=it.get('background'), file=it['file'], kept=keep, reason=why, **s))
        print(it['view'], it['kind'], it.get('background'), 'KEEP' if keep else 'DROP', why, s, flush=True)
    json.dump({'lead': a.lead, 'profile_status': prof['status'], 'rule': 'same as qa_composites.py', 'items': res},
              open(os.path.join(base, f'qa_composites_{a.suffix}.json'), 'w', encoding='utf-8'), indent=1)
    k = [r for r in res if r['kind'] == 'composite']
    print(a.lead, 'composites kept', sum(r['kept'] for r in k), 'of', len(k), '; images', sum(r['kept'] for r in res), flush=True)


if __name__ == '__main__':
    main()
