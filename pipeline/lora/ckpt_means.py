r"""Per-checkpoint means of dE76 / CLIP / DINO plus per-shot fails, from ckpt_scores_<lead>.jsonl.
    D:\studio_media\envs\comfy\python.exe -I ckpt_means.py <scores.jsonl>
"""
import json, sys
from collections import defaultdict
rows = defaultdict(list)
order = []
for l in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(l)
    if r['ckpt'] not in rows:
        order.append(r['ckpt'])
    rows[r['ckpt']].append(r)
print('| ckpt | n | dE76 mean | CLIP mean | DINO mean | fails |')
for k in order:
    v = rows[k]
    m = lambda f: sum(x[f] for x in v) / len(v)
    fails = [f"shot{x['shot']}:{'c1' if x['check1']!='PASS' else ''}{'c3' if x['check3']!='PASS' else ''}(dE {x['dE76']})"
             for x in v if x['check1'] != 'PASS' or x['check3'] != 'PASS']
    print(f"| {k} | {len(v)} | {m('dE76'):.2f} | {m('clip'):.3f} | {m('dino'):.3f} | {' '.join(fails) or '-'} |")
