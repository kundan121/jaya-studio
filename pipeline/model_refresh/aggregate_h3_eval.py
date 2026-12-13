r"""JAY-107: round-2 aggregation (aggregate_videos_r2.py logic, unchanged rules) for the H3 EVALUATION-ONLY clips.
Reads C:\work\studio_media_r2\eval_h3\logs\video_scores_h3.jsonl and the takes tagged video_h3_eval; prints the per-clip table and
the per-model roll-up (frames passing with and without the tail check M3), then accepted clips per GPU-hour.
A clip is "accepted" when every scored frame passes (strict) or every frame passes with M3 set aside.
Writes eval_h3\logs\video_summary_h3.json. usage: python.exe -I aggregate_h3_eval.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
E = 'C:/work/studio_media_r2/eval_h3/logs'
src = open(os.path.join(HERE, 'aggregate_videos_r2.py'), encoding='utf-8').read()
src = (src.replace("'video_scores.jsonl'\", \"'video_scores_r2.jsonl'\"", "'video_scores.jsonl'\", \"'video_scores_h3.jsonl'\"")
          .replace('\'"tag": "video_r1"\', \'"tag": "video_r2"\'', '\'"tag": "video_r1"\', \'"tag": "video_h3_eval"\'')
          .replace("'video_summary.json'\", \"'video_summary_r2.json'\"", "'video_summary.json'\", \"'video_summary_h3.json'\""))
# scores and summary live in the eval folder; takes.jsonl stays in the shared log folder
src = src.replace("src = open(os.path.join(HERE, 'aggregate_videos.py'), encoding='utf-8').read()",
                  "src = open(os.path.join(HERE, 'aggregate_videos.py'), encoding='utf-8').read().replace("
                  "\"os.path.join(L, 'video_scores.jsonl')\", \"os.path.join(r'" + E + "', 'video_scores.jsonl')\").replace("
                  "\"os.path.join(L, 'video_summary.json')\", \"os.path.join(r'" + E + "', 'video_summary.json')\")")
for need in ('video_scores_h3.jsonl', 'video_h3_eval', 'video_summary_h3.json', E):
    assert need in src, need
ns = {'__file__': os.path.join(HERE, 'aggregate_videos_r2.py')}
exec(compile(src, 'aggregate_videos(h3)', 'exec'), ns)

summary, clips, ok_ex = ns['summary'], ns['ns']['clips'], ns['pass_ex_m3']  # r2 keeps the inner namespace in its own `ns`
print('\n| Test | Clips | Accepted (all frames pass) | Accepted, M3 set aside | Render s total | Accepted / GPU-hour (strict / ex-M3) |')
print('|---|---|---|---|---|---|')
by = {}
for (t, m, s), fl in clips.items():
    v = summary[f'{t}|{m}|{s}']
    strict = v['pass'] == v['frames']
    exm3 = all(all(ok_ex(x) for x in leads.values()) for _, leads in fl)
    b = by.setdefault(t, [0, 0, 0, 0.0]); b[0] += 1; b[1] += strict; b[2] += exm3; b[3] += v['wall_s'] or 0
for t, (n, a1, a2, w) in sorted(by.items()):
    h = w / 3600
    print(f'| {t} | {n} | {a1}/{n} | {a2}/{n} | {round(w)} | {a1 / h:.2f} / {a2 / h:.2f} |' if h else f'| {t} | {n} | {a1}/{n} | {a2}/{n} | - | - |')
