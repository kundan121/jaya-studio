r"""JAY-83 (copy of the JAY-62 aggregator, round-2 inputs): aggregate image scores per model x test from image_scores.jsonl + the run_qa reports + takes.jsonl (times, memory).
"Raw pass" = every check that measured something passed, ignoring the not-yet-approved gates:
  check1 PASS (palette dE76/hue), check4/5/6 measured_result PASS or SKIPPED/not_visible, and (for info) identity cosine.
usage: python.exe -I aggregate_images.py  -> prints a markdown table and writes image_summary.json"""
import json, os, statistics as st, collections
L = r'D:\studio_media\logs\model_refresh'
recs = [json.loads(l) for l in open(os.path.join(L, 'image_scores_r2.jsonl'), encoding='utf-8')]
takes = [json.loads(l) for l in open(os.path.join(L, 'takes.jsonl'), encoding='utf-8') if '"tag": "image_r2"' in l]
# Excluded takes: Z-Image with --use-sage-attention gave NaN (black) images (14:2x, re-run without sage from 15:42);
# qwen_image_2512 s620103 waited behind a JAY-66 job on the same server (wall and peak contaminated).
EXCL_TAKES = {('sensenova_u16_bf16', '2026-12-08 05:02:12')}  # smoke take, same seed re-run in the batch
excluded = lambda t: any(t['model'] == m and t['ts'].startswith(p) for m, p in EXCL_TAKES)
from PIL import Image, ImageStat
black = lambda p: ImageStat.Stat(Image.open(p).convert('L').resize((64, 36))).mean[0] < 2
tinfo = collections.defaultdict(list)
for t in takes:
    if t['status'] == 'success' and not excluded(t):
        tinfo[(t['job'], t['model'])].append((t['exec_s'], max(t['gpu_peak_delta_mb'].values())))

def raw(rep):
    c = rep['frames'][0]['checks']; out = {}
    out['c1'] = c['check1']['result']; out['c1_dE'] = c['check1'].get('dE76')
    for k in ('check4', 'check5', 'check6'):
        m = c[k].get('measured_result') or c[k].get('result')
        out[k] = m
    out['c5_fail'] = [i for i, v in (c['check5'].get('items') or {}).items() if v == 'fail']
    out['c6_fail'] = [i for i, v in (c['check6'].get('items') or {}).items() if v == 'fail']
    sim = c['check3'].get('max_similarity', {})
    out['dino'] = sim.get('dinov2-base'); out['clip'] = sim.get('clip-vit-l-14-laion2b')
    ok = lambda v: v in ('PASS', 'NOT_VISIBLE', 'SKIPPED', None)
    out['verdict'] = rep.get('verdict')
    out['raw_pass'] = out['c1'] in ('PASS', 'NOT_VISIBLE') and all(ok(out[k]) for k in ('check4', 'check5', 'check6'))
    return out

per = collections.defaultdict(list)   # (test, model) -> list of per-image dicts (image passes only if every lead passes)
img = collections.defaultdict(dict)
for r in recs:
    if r.get('image') and os.path.exists(r['image']) and black(r['image']): continue  # sage-attention NaN output
    key = (r['test'], r['model'], r['seed'])
    if r.get('verdict') in ('CHARACTER_MISSING', 'QA_ERROR') or 'report' not in r:
        img[key][r['lead']] = {'raw_pass': False, 'why': r.get('verdict')}
    else:
        img[key][r['lead']] = raw(json.load(open(r['report'], encoding='utf-8')))
rows = []
for (test, model, seed), leads in sorted(img.items()):
    per[(test, model)].append({'seed': seed, 'pass': all(v['raw_pass'] for v in leads.values()), 'leads': leads})
summary = {}
print('| Test | Model | QA PASS | Raw pass | First-or-second-try | Palette dE (mean) | DINOv2 / CLIP identity (mean) | Fails seen | Time s | Peak GB |')
print('|---|---|---|---|---|---|---|---|---|---|')
for (test, model), xs in sorted(per.items()):
    xs.sort(key=lambda x: x['seed'])
    n = sum(x['pass'] for x in xs); nv = sum(all(v.get('verdict') == 'PASS' for v in x['leads'].values()) for x in xs); first2 = any(x['pass'] for x in xs[:2])
    leads = [v for x in xs for v in x['leads'].values() if 'c1' in v]
    dE = st.mean([v['c1_dE'] for v in leads if v.get('c1_dE') is not None] or [float('nan')])
    dino = st.mean([v['dino'] for v in leads if v.get('dino')] or [float('nan')]); clip = st.mean([v['clip'] for v in leads if v.get('clip')] or [float('nan')])
    fails = collections.Counter()
    for v in leads:
        if v['c1'] == 'FAIL': fails['palette'] += 1
        if v.get('check4') == 'FAIL': fails['proportions'] += 1
        for i in v['c5_fail'] + v['c6_fail']: fails[i] += 1
    for x in xs:
        for ld, v in x['leads'].items():
            if 'why' in v: fails[v['why']] += 1
    ti = tinfo.get((test, model), [])
    t_s = st.mean([a for a, _ in ti]) if ti else None; mem = max([b for _, b in ti]) / 1024 if ti else None
    summary[f'{test}|{model}'] = {'official_pass': nv, 'raw_pass': n, 'n': len(xs), 'first_or_second': first2, 'dE': dE, 'dino': dino, 'clip': clip,
                                  'fails': dict(fails), 'time_s': t_s, 'peak_gb': mem, 'seeds': xs}
    print(f"| {test} | {model} | {nv}/{len(xs)} | {n}/{len(xs)} | {'yes' if first2 else 'no'} | {dE:.1f} | {dino:.3f} / {clip:.3f} | "
          f"{', '.join(f'{k}x{v}' for k, v in fails.most_common(4)) or '-'} | {t_s and round(t_s)} | {mem and round(mem, 1)} |")
json.dump(summary, open(os.path.join(L, 'image_summary_r2.json'), 'w', encoding='utf-8'), indent=1, default=str)
