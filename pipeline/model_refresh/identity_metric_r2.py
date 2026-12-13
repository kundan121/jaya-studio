r"""JAY-83 job A4: DINOv3 ViT-L/16 vs CLIP ViT-L-14 (current check-3 gate) vs DINOv2-base as the Continuity QA identity metric.
Labelled set: every crop already scored by Continuity QA in rounds 1 and 2 (image_scores*.jsonl, video_scores.jsonl; bbox = the
lead's crop), plus the Bible's own chosen views (calibrate.py positives). For each crop and metric: best similarity to the
lead's own references (pos) and to the other lead's references (neg), embedded the same way as qa_lib.check3 (autocrop refs,
square pad, CLS/pooled, L2 norm).
Separation reported per metric:
 1. who-is-who: AUC(own-ref sims vs other-lead sims) and rank-1 accuracy (own > other);
 2. on-model vs off-model: AUC of own-ref sim between crops whose QA design checks (5/6) PASSED and crops that FAILED them,
    plus prompt-only takes (t4, never on-model) as extra negatives;
 3. the best threshold (Youden J) on test 2 and its balanced accuracy; CLIP's current 0.80 shown for comparison.
A threshold for DINOv3 is proposed only if it separates better than CLIP on both tests. Nothing is written to the profiles.
usage: python.exe -I identity_metric_r2.py [--device cuda:0] [--dinov3 C:\work\studio_media_r2\models\qa\dinov3-vitl16]"""
import argparse, json, os, sys, time
import numpy as np
from PIL import Image
QA = r'D:\youtube_channel\pipeline\continuity_qa'
sys.path.insert(0, QA)
import qa_lib as q  # noqa: E402
LOG = r'D:\studio_media\logs\model_refresh'
SCORES = ['image_scores.jsonl', 'image_scores_r2.jsonl', 'video_scores.jsonl']

ap = argparse.ArgumentParser(); ap.add_argument('--device', default='cuda:0')
ap.add_argument('--dinov3', default=r'C:\work\studio_media_r2\models\qa\dinov3-vitl16')
a = ap.parse_args()

import torch  # noqa: E402
from transformers import AutoImageProcessor, AutoModel  # noqa: E402
emb = q.Embedder(a.device)
d3p = AutoImageProcessor.from_pretrained(a.dinov3, local_files_only=True)
d3m = AutoModel.from_pretrained(a.dinov3, local_files_only=True, torch_dtype=torch.float32).to(emb.dev).eval()  # fp32: DINOv3 overflows to NaN in fp16

def embed(imgs):
    out = emb.embed(imgs)
    sq = [emb.square(i) for i in imgs]
    with torch.no_grad():
        x = d3p(images=sq, return_tensors='pt').to(emb.dev)
        o = d3m(pixel_values=x['pixel_values'].float())
        v = o.pooler_output if getattr(o, 'pooler_output', None) is not None else o.last_hidden_state[:, 0]
    out['dinov3-vitl16'] = torch.nn.functional.normalize(v.float(), dim=-1).cpu().numpy()
    return out

METRICS = ['clip-vit-l-14-laion2b', 'dinov2-base', 'dinov3-vitl16']
profs = {l: json.load(open(os.path.join(QA, 'profiles', f'{l}.json'), encoding='utf-8')) for l in ('hollis', 'mosh')}
refs = {}
for l, p in profs.items():
    files = [r['file'] for r in p['check3_identity']['references']]
    refs[l] = (files, embed([q.autocrop(Image.open(f)) for f in files]))

rows = []
def add(img, lead, kind, label, src, exclude_file=None):
    e = embed([img]); other = 'mosh' if lead == 'hollis' else 'hollis'
    r = {'src': src, 'lead': lead, 'kind': kind, 'label': label}
    for m in METRICS:
        s = refs[lead][1][m] @ e[m][0]
        if exclude_file and os.path.normcase(exclude_file) in [os.path.normcase(f) for f in refs[lead][0]]:
            s = np.delete(s, [os.path.normcase(f) for f in refs[lead][0]].index(os.path.normcase(exclude_file)))
        r[m] = {'pos': float(s.max()), 'neg': float((refs[other][1][m] @ e[m][0]).max())}
    rows.append(r)

# Bible chosen views (on-model by definition; leave-one-out against the references)
for lead in profs:
    base = rf'D:\youtube_channel\characters\{lead}\sheets'
    sel = json.load(open(os.path.join(base, 'selected.json'), encoding='utf-8'))
    for k, v in sel.items():
        if k.startswith('_') or not isinstance(v, str) or k == 'hands' or k.startswith('mouth_'): continue
        f = os.path.join(base, v); add(q.autocrop(Image.open(f).convert('RGB')), lead, 'sheet', 'on', f, exclude_file=f)

# scored takes
for sf in SCORES:
    for line in open(os.path.join(LOG, sf), encoding='utf-8'):
        r = json.loads(line)
        if not r.get('bbox') or not os.path.exists(r['image']): continue
        x, y, w, h = r['bbox']
        if w < 32 or h < 32: continue
        crop = Image.open(r['image']).convert('RGB').crop((x, y, x + w, y + h))
        design = (r.get('check5'), r.get('check6'))
        if r['test'].startswith('t4'): label = 'off'              # prompt-only: never the sheet character
        elif 'FAIL' in design: label = 'off'
        elif design == ('PASS', 'PASS'): label = 'on'
        else: label = None                                         # incomplete: used for who-is-who only
        add(crop, r['lead'], 'video' if 'video' in sf else 'image', label, f"{sf}:{r['test']}:{r['model']}:{r['seed']}:{os.path.basename(r['image'])}")
print(len(rows), 'crops', flush=True)

def auc(p, n):
    p, n = np.asarray(p), np.asarray(n)
    return float(((p[:, None] > n[None]).sum() + 0.5 * (p[:, None] == n[None]).sum()) / (len(p) * len(n)))

res = {'created': time.strftime('%Y-%m-%d %H:%M:%S'), 'n_crops': len(rows),
       'n_on': sum(r['label'] == 'on' for r in rows), 'n_off': sum(r['label'] == 'off' for r in rows), 'metrics': {}}
for m in METRICS:
    P = [r[m]['pos'] for r in rows]; N = [r[m]['neg'] for r in rows]
    on = np.array([r[m]['pos'] for r in rows if r['label'] == 'on']); off = np.array([r[m]['pos'] for r in rows if r['label'] == 'off'])
    cand = np.unique(np.round(np.concatenate([on, off]), 3))
    best = max(cand, key=lambda t: (on >= t).mean() + (off < t).mean())
    o = {'who_auc': round(auc(P, N), 4), 'who_rank1': round(float(np.mean(np.array(P) > np.array(N))), 4),
         'onoff_auc': round(auc(on, off), 4), 'on_mean': round(float(on.mean()), 4), 'off_mean': round(float(off.mean()), 4),
         'gap_in_sd': round(float((on.mean() - off.mean()) / np.sqrt((on.var() + off.var()) / 2)), 3),
         'best_threshold': float(best), 'best_bal_acc': round(float(((on >= best).mean() + (off < best).mean()) / 2), 4)}
    if m == 'clip-vit-l-14-laion2b':
        o['current_0.80_bal_acc'] = round(float(((on >= 0.80).mean() + (off < 0.80).mean()) / 2), 4)
        o['current_0.80_pass_rate_on'] = round(float((on >= 0.80).mean()), 4); o['current_0.80_pass_rate_off'] = round(float((off >= 0.80).mean()), 4)
    res['metrics'][m] = o
    print(m, o, flush=True)
c, d = res['metrics']['clip-vit-l-14-laion2b'], res['metrics']['dinov3-vitl16']
res['dinov3_better'] = d['who_auc'] > c['who_auc'] and d['onoff_auc'] > c['onoff_auc']
res['proposal'] = (f"DINOv3 threshold {d['best_threshold']:.3f}" if res['dinov3_better'] else 'no threshold proposed: DINOv3 does not separate better than CLIP on both tests')
out = os.path.join(LOG, 'r2_identity_metric.json'); json.dump({**res, 'rows': rows}, open(out, 'w', encoding='utf-8'), indent=1)
print(res['proposal']); print(out)
