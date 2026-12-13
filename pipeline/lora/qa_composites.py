r"""JAY-9: Continuity QA on the LoRA composites before training (owner card 7df1577a: "every composite goes through
Continuity QA before training").

Compositing only changes the pixels around the character, so the checks it can break are palette (check 1, the
background can leak into the colour mask) and identity (check 3, CLIP >= 0.80). Each composite is cropped to its
matte's box and scored with the v1.0 profile; its original view is scored the same way. A composite is kept when
it does not do worse than its original: no check-1 FAIL where the original has none, and CLIP >= 0.80 (or not lower
than the original's score minus 0.02 where the original itself is under 0.80). Originals are always kept.
The matte check (at most 400 solid character pixels cut away) already ran in composite.py.

usage (comfy env): D:\studio_media\envs\comfy\python.exe -I qa_composites.py
Writes D:\studio_media\lora\<lead>\dataset_qa\ (kept images + captions) and qa_composites.json.
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

QA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'continuity_qa')
sys.path.insert(0, QA)
import qa_lib as q  # noqa: E402

ROOT = r'D:\studio_media\lora'
CLIP = 'clip-vit-l-14-laion2b'


def box_crop(img, matte, pad=12):
    if not os.path.exists(matte):  # sitting/lying views get no matte (no composites); score the whole original
        return img
    a =np.asarray(Image.open(matte).convert('L')) > 127
    ys, xs = np.nonzero(a)
    if not len(ys):
        return img
    return img.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(img.width, xs.max() + pad), min(img.height, ys.max() + pad)))


def main():
    emb = q.Embedder()
    for lead in ('hollis', 'mosh'):
        prof = json.load(open(os.path.join(QA, 'profiles', f'{lead}.json'), encoding='utf-8'))
        if not prof['status'].startswith('v1.0'):
            sys.exit('profile is not v1.0')
        _, R = q.reference_embeddings(emb, prof)
        man = json.load(open(os.path.join(ROOT, lead, 'composite_manifest.json'), encoding='utf-8'))
        out = os.path.join(ROOT, lead, 'dataset_qa')
        os.makedirs(out, exist_ok=True)
        mattes = os.path.join(ROOT, lead, 'mattes')

        def score(path, view):
            img = Image.open(path).convert('RGB')
            crop = box_crop(img, os.path.join(mattes, f'{view}.png'))
            e = {k: v[0] for k, v in emb.embed([crop]).items()}
            c1, c3 = q.check1(crop, prof), q.check3(e, R, prof)
            return {'check1': c1['result'], 'dE76': c1.get('dE76'), 'check3': c3['result'], 'clip': c3['max_similarity'][CLIP]}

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
            r = dict(view=it['view'], kind=it['kind'], background=it.get('background'), file=it['file'], kept=keep, reason=why, **s)
            res.append(r)
            print(lead, r['view'], r['kind'], r['background'], 'KEEP' if keep else 'DROP', why, s, flush=True)
        json.dump({'lead': lead, 'profile_status': prof['status'], 'rule': __doc__.strip().splitlines()[0], 'items': res},
                  open(os.path.join(ROOT, lead, 'qa_composites.json'), 'w', encoding='utf-8'), indent=1)
        k = [r for r in res if r['kind'] == 'composite']
        print(lead, 'composites kept', sum(r['kept'] for r in k), 'of', len(k), '; dataset_qa images', sum(r['kept'] for r in res), flush=True)


if __name__ == '__main__':
    main()
