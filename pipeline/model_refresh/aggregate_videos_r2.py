r"""JAY-83: round-2 version of aggregate_videos.py (Continuity QA over extracted video frames).
Reads video_scores_r2.jsonl and the takes tagged video_r2, prints the per-clip table, then a per-model roll-up over all
seeds and shots (frames passing, palette dE, identity, top fails, render time). Writes video_summary_r2.json.
usage: python.exe -I aggregate_videos_r2.py"""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'aggregate_videos.py'), encoding='utf-8').read()
src = (src.replace("'video_scores.jsonl'", "'video_scores_r2.jsonl'").replace('"tag": "video_r1"', '"tag": "video_r2"')
          .replace("'video_summary.json'", "'video_summary_r2.json'"))
ns = {'__file__': os.path.join(HERE, 'aggregate_videos.py')}
exec(compile(src, 'aggregate_videos(r2)', 'exec'), ns)
summary = ns['summary']

roll = collections.defaultdict(lambda: {'clips': 0, 'frames': 0, 'pass': 0, 'dE': [], 'clip': [], 'fails': collections.Counter(), 'wall': []})
for key, v in summary.items():
    t, m, s = key.split('|')
    r = roll[m]; r['clips'] += 1; r['frames'] += v['frames']; r['pass'] += v['pass']
    r['dE'] += v['dE']; r['clip'] += v['clip']; r['fails'].update(v['fails'])
    if v['wall_s']: r['wall'].append(v['wall_s'])
# Second pass rate that ignores the tail check M3 (ring count / tip colour), which motion blur and the tail leaving frame
# make fragile in video. Both numbers are reported; M3 is still a Bible item.
ok = lambda v: v in ('PASS', 'NOT_VISIBLE', 'SKIPPED', None)
def pass_ex_m3(v):
    if 'c1' not in v: return False
    if v['c1'] not in ('PASS', 'NOT_VISIBLE') or not ok(v.get('check4')): return False
    for k, items in (('check5', v['c5_fail']), ('check6', v['c6_fail'])):
        if not ok(v.get(k)) and not (items and set(items) <= {'M3'}): return False
    return True
exm3 = collections.Counter()
for (t, m, s), fl in ns['clips'].items():
    exm3[m] += sum(all(pass_ex_m3(v) for v in leads.values()) for _, leads in fl)
print('\n| Model | Clips | Frames passing | Passing, tail check (M3) set aside | Palette dE mean | CLIP identity mean (min) | Top fails | Median render s |')
print('|---|---|---|---|---|---|---|---|')
for m, r in sorted(roll.items(), key=lambda kv: -kv[1]['pass'] / max(kv[1]['frames'], 1)):
    f = lambda xs, agg: f'{agg(xs):.2f}' if xs else '-'
    print(f"| {m} | {r['clips']} | {r['pass']}/{r['frames']} ({100 * r['pass'] / max(r['frames'], 1):.0f}%) | "
          f"{exm3[m]}/{r['frames']} ({100 * exm3[m] / max(r['frames'], 1):.0f}%) | {f(r['dE'], st.mean)} | "
          f"{f(r['clip'], st.mean)} ({f(r['clip'], min)}) | {', '.join(f'{k}x{n}' for k, n in r['fails'].most_common(3)) or '-'} | "
          f"{round(st.median(r['wall'])) if r['wall'] else '-'} |")
