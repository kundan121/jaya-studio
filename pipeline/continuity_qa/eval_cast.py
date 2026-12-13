r"""Validate the 'no extra characters' check (vlm.cast_list + vlm.cast_verdict) before it is adopted (JAY-231,
Art Director comment 34113ba3 decision 3).
Labels (by eye, contact sheets in tmp\kfqa\sheets_k403cA):
  positives  = pass 1 s620201 f32-112 and s620203 f80-112 (extra quadruped raccoon clearly visible), 9 frames
  negatives  = all 24 pass 2 frames (--two prompt; no extra creature on any)
  extra_neg  = the other 15 pass 1 frames (no extra creature seen), reported separately
Expected cast for v3_two_chars: 2 (Hollis, Mosh), both clothed.
  new_neg    = pass 2 seeds 620204-06 (24 frames, 13 Dec, no extra creature by eye), reported separately
--zoom (v2): vlm.cast_check = whole frame + floor-tile zoom pass (v1 missed s620201 f32).
usage: D:\studio_media\envs\comfy\python.exe -I eval_cast.py [--zoom] [--out <jsonl>]
"""
import argparse, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vlm  # noqa: E402
from PIL import Image  # noqa: E402

V1 = r'D:\studio_media\tmp\kfqa\vframes_k403cA\v3_two_chars'
V2 = r'D:\studio_media\tmp\kfqa\vframes_k403cAtwo\v3_two_chars'
POS = {620201: range(32, 113, 16), 620203: range(80, 113, 16)}
P2_SEEDS = (620201, 620202, 620203)   # the pass-2 negatives are the 24 frames the Art Director named, not later seeds

ap = argparse.ArgumentParser(); ap.add_argument('--out', default=None); ap.add_argument('--zoom', action='store_true')
a = ap.parse_args()
a.out = a.out or r'D:\studio_media\logs\continuity_qa\cast_eval_k403cA' + ('_v2' if a.zoom else '') + '.jsonl'
done = set()
if os.path.exists(a.out):
    done = {json.loads(l)['image'] for l in open(a.out, encoding='utf-8')}


def fr(p):
    m = re.search(r'_s(\d+)_(\d+)_\.png$', p); return int(m.group(1)), int(m.group(2))


rows = []
for p in sorted(glob.glob(os.path.join(V1, '*.png'))):
    s, f = fr(p); rows.append((p, 'positive' if f in POS.get(s, ()) else 'extra_neg'))
for p in sorted(glob.glob(os.path.join(V2, '*.png'))):
    rows.append((p, 'negative' if fr(p)[0] in P2_SEEDS else 'new_neg'))
assert sum(1 for _, l in rows if l == 'positive') == 9 and sum(1 for _, l in rows if l == 'negative') == 24, 'label set changed'

for p, lab in rows:
    if p in done: continue
    im = Image.open(p).convert('RGB')
    if a.zoom:
        v, raw = vlm.cast_check(im, 2)
    else:
        chars, meta = vlm.cast_list(im); v = vlm.cast_verdict(chars, 2)
        raw = {'characters': chars, 'vlm': {k: meta.get(k) for k in ('model', 'options', 'prompt_version', 'eval_s')}}
    rec = {'image': p, 'label': lab, 'seed': fr(p)[0], 'frame': fr(p)[1], **v, **raw}
    with open(a.out, 'a', encoding='utf-8') as fh: fh.write(json.dumps(rec) + '\n')
    print(json.dumps({k: rec[k] for k in ('label', 'seed', 'frame', 'result', 'count', 'rules')}), flush=True)

R = [json.loads(l) for l in open(a.out, encoding='utf-8')]
print('\nrule                  label      n  FAIL  PASS')
for rule in ('count', 'unclothed', 'floor_unclothed_head', 'either'):
    for lab in ('positive', 'negative', 'extra_neg', 'new_neg'):
        xs = [r for r in R if r['label'] == lab]
        fl = sum(1 for r in xs if (r['rules'] if rule == 'either' else rule in r['rules']))
        print(f'{rule:20s}  {lab:9s} {len(xs):2d}  {fl:4d}  {len(xs) - fl:4d}')
vlm.unload()
