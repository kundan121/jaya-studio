r"""JAY-168: print the H-M4b (Hollis hands) answer, reason and check-6 result for each Hollis row of a scores jsonl.
    D:\studio_media\envs\comfy\python.exe -I hands_m4b_report.py <scores.jsonl> [<out.jsonl>]
"""
import json
import sys


def find(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        for v in o.values():
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r is not None:
                return r
    return None


out = []
for line in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(line)
    if r.get('lead') != 'hollis' or not r.get('report'):
        continue
    rep = json.load(open(r['report'], encoding='utf-8'))
    c6 = rep['frames'][0]['checks'].get('check6', {})
    o = {'image': r['image'], 'verdict': r.get('verdict'), 'check6': r.get('check6'), 'check6_fails': r.get('check6_fails'),
         'H-M4b': (c6.get('answers') or {}).get('H-M4b'), 'H-M4b_verdict': (c6.get('questions') or {}).get('H-M4b')}
    out.append(o)
    print(json.dumps(o, ensure_ascii=False))
if len(sys.argv) > 2:
    with open(sys.argv[2], 'a', encoding='utf-8') as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')
