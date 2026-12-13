r"""JAY-62: aggregate Continuity QA results of extracted video frames (score_images.py --root jay62_vframes --out video_scores.jsonl).
A frame passes when every lead in it raw-passes (same rule as aggregate_images.raw). Prints a markdown table and writes video_summary.json.
usage: python.exe -I aggregate_videos.py"""
import collections, json, os, re, statistics as st, sys
sys.argv = sys.argv[:1]
L = r'D:\studio_media\logs\model_refresh'
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'aggregate_images.py'), encoding='utf-8').read()
ns = {}; exec(src.split('per = collections.defaultdict')[0].split('recs = [')[0], ns)  # imports only
exec('def raw(rep):' + src.split('def raw(rep):')[1].split('\nper = ')[0], ns)
raw = ns['raw']
recs = [json.loads(l) for l in open(os.path.join(L, 'video_scores.jsonl'), encoding='utf-8')]
takes = [json.loads(l) for l in open(os.path.join(L, 'takes.jsonl'), encoding='utf-8') if '"tag": "video_r1"' in l]
frames = collections.defaultdict(dict)
for r in recs:
    fr = int(re.search(r'_(\d{5})_\.png$', r['image']).group(1))
    key = (r['test'], r['model'], r['seed'], fr)
    if r.get('verdict') in ('CHARACTER_MISSING', 'QA_ERROR') or 'report' not in r:
        frames[key][r['lead']] = {'raw_pass': False, 'why': r.get('verdict')}
    else:
        frames[key][r['lead']] = raw(json.load(open(r['report'], encoding='utf-8')))
clips = collections.defaultdict(list)
for (t, m, s, fr), leads in sorted(frames.items()):
    clips[(t, m, s)].append((fr, leads))
summary = {}
print('| Test | Model | Seed | Frames passing | Palette dE mean (max) | DINOv2 / CLIP identity mean (min) | Fails seen | Render s | Peak GB card0/card1 |')
print('|---|---|---|---|---|---|---|---|---|')
for (t, m, s), fl in sorted(clips.items()):
    n = sum(all(v['raw_pass'] for v in leads.values()) for _, leads in fl)
    vs = [v for _, leads in fl for v in leads.values() if 'c1' in v]
    dEs = [v['c1_dE'] for v in vs if v.get('c1_dE') is not None]
    dino = [v['dino'] for v in vs if v.get('dino')]; clip = [v['clip'] for v in vs if v.get('clip')]
    fails = collections.Counter()
    for v in vs:
        if v['c1'] == 'FAIL': fails['palette'] += 1
        if v.get('check4') == 'FAIL': fails['proportions'] += 1
        for i in v['c5_fail'] + v['c6_fail']: fails[i] += 1
    for _, leads in fl:
        for v in leads.values():
            if 'why' in v: fails[v['why']] += 1
    base = m[:-4] if m.endswith('_par') else m
    tk = [x for x in takes if x['job'] == t and x['model'] == base and f'seed={s}' in x.get('note', '') and x['status'] == 'success']
    tt = tk[-1]['wall_s'] if tk else None
    pk = '/'.join(str(round(tk[-1]['gpu_peak_mb'][g] / 1024, 1)) for g in ('0', '1')) if tk else '-'
    summary[f'{t}|{m}|{s}'] = {'frames': len(fl), 'pass': n, 'dE': dEs, 'dino': dino, 'clip': clip, 'fails': dict(fails), 'wall_s': tt}
    f = lambda xs, agg: f'{agg(xs):.2f}' if xs else '-'
    print(f"| {t} | {m} | {s} | {n}/{len(fl)} | {f(dEs, st.mean)} ({f(dEs, max)}) | {f(dino, st.mean)} / {f(clip, st.mean)} ({f(dino, min)}) | "
          f"{', '.join(f'{k}x{v}' for k, v in fails.most_common(4)) or '-'} | {tt and round(tt)} | {pk} |")
json.dump(summary, open(os.path.join(L, 'video_summary.json'), 'w', encoding='utf-8'), indent=1)
