r"""JAY-9: vision-model checks 4-6 (run_qa.py logic, raw results before gating) on the LoRA checkpoint test images.
Checks 1 and 3 are in ckpt_scores_<lead>.jsonl (score_ckpt.py). Images have a plain background -> qa_lib.autocrop.
usage: D:\studio_media\envs\comfy\python.exe -I ckpt_vlm.py --lead mosh [--only ws2-000012,final] [--table]
Writes D:\studio_media\logs\lora\ckpt_vlm_<lead>.jsonl (appends; an image already scored is skipped) and, with --table,
prints a per-checkpoint summary (raw PASS counts and the items that failed).
"""
import argparse, glob, json, os, sys, time
from collections import defaultdict
QA = r'D:\youtube_channel\pipeline\continuity_qa'
sys.path.insert(0, QA)
import qa_lib as q  # noqa: E402
import vlm  # noqa: E402
from PIL import Image  # noqa: E402
import atexit  # noqa: E402
sys.path.insert(1, r'D:\youtube_channel\pipeline')
import gpu_release  # noqa: E402
atexit.register(gpu_release.ollama_unload, [vlm.MODEL], why='ckpt_vlm.py')  # free both cards when the batch ends (JAY-66)
WHO = {'hollis': 'Hollis, a tabby cat woman', 'mosh': 'Mosh, a raccoon man'}  # same as run_qa.py


def score(path, lead, prof, qset):
    crop = q.autocrop(Image.open(path).convert('RGB'))
    c4 = vlm.check4(crop, WHO[lead], prof)
    upright = (c4.get('framing') or c4.get('landmarks') or {}).get('upright')
    reg, _ = vlm.regions(crop, WHO[lead])
    out = {'check4': {'result': c4.get('result'), 'note': c4.get('note'), 'detail': {k: c4.get(k) for k in ('ratios', 'fails') if k in c4}}}
    for c in ('check5', 'check6'):
        ans, _ = vlm.questions(crop, WHO[lead], qset[c])
        ans = vlm.apply_framing(qset[c], ans, reg)
        res, items, per_q = vlm.score(qset[c], ans, upright)
        out[c] = {'result': res, 'failed': [k for k, v in per_q.items() if v in ('fail', 'review', 'missing')],
                  'items': items, 'answers': ans}
    return out


def table(path):
    by = defaultdict(list); order = []
    for l in open(path, encoding='utf-8'):
        r = json.loads(l)
        if r['ckpt'] not in by: order.append(r['ckpt'])
        by[r['ckpt']].append(r)
    print('| ckpt | n | check4 PASS | check5 PASS | check6 PASS | failed items (shot: item) |')
    for k in order:
        v = by[k]; n = len(v)
        cnt = {c: sum(1 for r in v if r['checks'][c]['result'] in ('PASS', 'NOT_VISIBLE')) for c in ('check4', 'check5', 'check6')}
        fails = []
        for r in sorted(v, key=lambda r: r['shot']):
            for c in ('check4', 'check5', 'check6'):
                cr = r['checks'][c]
                if cr['result'] not in ('PASS', 'NOT_VISIBLE'):
                    what = ','.join(map(str, cr.get('failed') or [])) or cr['result']
                    fails.append(f"s{r['shot']}:{c[-1]}:{what}")
        print(f"| {k} | {n} | {cnt['check4']} | {cnt['check5']} | {cnt['check6']} | {' '.join(fails) or '-'} |")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--lead', required=True); ap.add_argument('--only'); ap.add_argument('--table', action='store_true')
    a = ap.parse_args()
    out = rf'D:\studio_media\logs\lora\ckpt_vlm_{a.lead}.jsonl'
    if not a.table:
        prof = json.load(open(os.path.join(QA, 'profiles', f'{a.lead}.json'), encoding='utf-8'))
        qset = vlm.load_questions(a.lead)
        done = set()
        if os.path.exists(out):
            done = {json.loads(l)['image'] for l in open(out, encoding='utf-8')}
        only = set(a.only.split(',')) if a.only else None
        for p in sorted(glob.glob(rf'D:\studio_media\output\jay9_ckpt\{a.lead}\*\shot*_s*_.png')):
            ck = os.path.basename(os.path.dirname(p)); shot = int(os.path.basename(p)[4])
            if p in done or (only and ck not in only):
                continue
            t0 = time.time()
            try:
                checks = score(p, a.lead, prof, qset)
                errs = 0
            except Exception as e:  # not recorded, so a re-run retries it; stop after 3 errors in a row
                errs = locals().get('errs', 0) + 1
                print('ERROR', ck, shot, repr(e)[:300], flush=True)
                if errs >= 3:
                    sys.exit('3 errors in a row, stopping')
                continue
            rec = {'lead': a.lead, 'ckpt': ck, 'shot': shot, 'image': p, 'vlm': vlm.MODEL, 'secs': round(time.time() - t0, 1), 'checks': checks}
            with open(out, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            print(ck, shot, {c: checks[c]['result'] for c in checks}, rec['secs'], 's', flush=True)
    if os.path.exists(out):
        table(out)
