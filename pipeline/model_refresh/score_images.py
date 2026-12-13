r"""JAY-62: score test keyframes with the JAY-9 Continuity QA (run_qa.py, checks 1-6).
For each image the vision model (vlm.ask, temperature 0, seed 1) gives the bounding box of each lead in it; run_qa.py then
crops and scores. Thresholds are not approved yet (identity null, profiles DRAFT), so verdicts are mostly INCOMPLETE:
the comparison uses the raw results (each check's PASS/FAIL where it ran, palette dE, identity cosine).
usage: python.exe -I score_images.py [--glob t1_*] [--no-vlm]
Writes D:\studio_media\logs\model_refresh\image_scores.jsonl (one line per image x lead).
"""
import argparse, glob, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
QA = os.path.join(os.path.dirname(HERE), 'continuity_qa')
sys.path.insert(0, QA)
import vlm  # noqa: E402
from PIL import Image  # noqa: E402
import atexit  # noqa: E402
sys.path.insert(1, os.path.dirname(HERE))
import gpu_release  # noqa: E402
# JAY-66: unload the vision model when the batch ends, also on error or Ctrl+C (calls use keep_alive 60s as a backstop)
atexit.register(gpu_release.ollama_unload, [vlm.MODEL], why='score_images.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
ROOT = r'D:\studio_media\output\mr8190\jay62'
OUT = r'D:\studio_media\logs\model_refresh\image_scores.jsonl'
QA_OUT = r'D:\studio_media\logs\continuity_qa\shots'
WHO = {'hollis': 'a tall slim cat woman with tan fur, a green cardigan and black trousers',
       'mosh': 'a round chunky raccoon man in a mustard-yellow hoodie'}
LEADS = {'t1': ['hollis'], 't2': ['mosh'], 't3': ['hollis', 'mosh'], 't4': ['hollis'], 't6': ['hollis'],
         'v1': ['hollis'], 'v2': ['hollis'], 'v3': ['hollis', 'mosh'], 'v4': ['mosh']}  # v* = extracted video frames


def bbox(img, lead):
    schema = {'type': 'object', 'properties': {'present': {'type': 'boolean'}, **{k: {'type': 'integer', 'minimum': 0, 'maximum': 1000}
              for k in ('x0', 'y0', 'x1', 'y1')}}, 'required': ['present', 'x0', 'y0', 'x1', 'y1']}
    prompt = (f'Find {WHO[lead]} in this image. Say whether that character is present. Give the tightest box that contains the whole '
              f'character, including ears, tail, hands and feet, as coordinates on a 0-1000 scale (x0,y0 top-left, x1,y1 bottom-right; '
              f'x=0 left edge, y=0 top edge).')
    ans, meta = vlm.ask(img, prompt, schema)
    if not ans.get('present'):
        return None, ans
    W, H = img.size; pad = 0.02
    x0 = max(0, int((ans['x0'] / 1000 - pad) * W)); y0 = max(0, int((ans['y0'] / 1000 - pad) * H))
    x1 = min(W, int((ans['x1'] / 1000 + pad) * W)); y1 = min(H, int((ans['y1'] / 1000 + pad) * H))
    return (x0, y0, x1 - x0, y1 - y0), ans


def summarise(rep):
    f = rep['frames'][0]['checks']
    s = {'verdict': rep['verdict']}
    for c, v in f.items():
        s[c] = v.get('result')
    c1 = f.get('check1', {}); c3 = f.get('check3', {}); c2 = f.get('check2', {})
    s['c1_dE76'] = c1.get('dE76'); s['c1_dhue'] = c1.get('dhue')
    s['c2_advisory_fails'] = sum(1 for r in c2.get('regions', []) if r.get('result') == 'ADVISORY_FAIL')
    s['c3_dino'] = c3.get('max_similarity', {}).get('dinov2-base'); s['c3_clip'] = c3.get('max_similarity', {}).get('clip-vit-l-14-laion2b')
    for c in ('check5', 'check6'):
        # JAY-168 12 Dec: item results are lowercase ('fail'); the old == 'FAIL' always gave an empty list
        s[c + '_fails'] = [i for i, v in (f.get(c, {}).get('items') or {}).items() if str(v).upper() == 'FAIL'] if isinstance(f.get(c, {}).get('items'), dict) else None
    return s


ap = argparse.ArgumentParser(); ap.add_argument('--glob', default='t*'); ap.add_argument('--no-vlm', action='store_true')
ap.add_argument('--root', default=ROOT); ap.add_argument('--out', default=OUT); ap.add_argument('--prefix', default='jay62')
ap.add_argument('--shard', default='0/1', help='k/n: this worker scores every n-th image from k (JAY-9 11 Dec: parallel workers fill the gaps between vision-model calls)')
# JAY-231 (13 Dec 2026, Art Director 34113ba3 decision 3, validated in continuity_qa\eval_cast.py --zoom: 9/9 positives,
# 0/63 false fails): 'no extra characters' check. One row per image with lead 'cast'; expected cast = number of leads.
ap.add_argument('--cast', action='store_true', help='also run the no-extra-characters check (vlm.cast_check)')
ap.add_argument('--cast-only', action='store_true', help='run only the no-extra-characters check')
# JAY-9 13 Dec 2026: prop-presence check (continuity_qa\prop_check.py, validated by eval_prop.py on s620201-06 + trim:
# 0/7 missing frames pass, 0/53 present frames fail). PROVISIONAL until the Art Director adopts it. One row per image and prop
# with lead 'prop:<name>'. Opt-in: list the props the shot's script has in hand, e.g. --props notice.
ap.add_argument('--props', default='', help='comma list of held props to check (names in prop_check.PROPS)')
a = ap.parse_args(); ROOT, OUT = a.root, a.out
a.cast = a.cast or a.cast_only
PROPS = [s for s in a.props.split(',') if s]
if PROPS:
    import prop_check  # noqa: E402
SK, SN = map(int, a.shard.split('/')); _n = -1
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding='utf-8'):
        r = json.loads(line); done.add((r['image'], r['lead']))
for d in sorted(glob.glob(os.path.join(ROOT, a.glob))):
    tid = os.path.basename(d)
    for p in sorted(glob.glob(os.path.join(d, '*.png'))):
        _n += 1
        if _n % SN != SK: continue
        if a.cast and LEADS.get(tid[:2]) and (p, 'cast') not in done:
            v, raw = vlm.cast_check(Image.open(p).convert('RGB'), len(LEADS[tid[:2]]))
            rec = {'image': p, 'test': tid, 'model': re.sub(r'_s\d+_\d+_?$', '', os.path.basename(p)[:-4]),
                   'seed': int(re.search(r'(?:^|_)s(\d+)_', os.path.basename(p)).group(1)), 'lead': 'cast',
                   'verdict': v['result'], 'cast': v, **raw}
            with open(OUT, 'a', encoding='utf-8') as f: f.write(json.dumps(rec) + '\n')
            print(json.dumps({k: rec.get(k) for k in ('test', 'model', 'seed', 'lead', 'verdict')} | {'rules': v['rules'], 'count': v['count']}), flush=True)
        for pn in PROPS:
            if (p, 'prop:' + pn) in done: continue
            v = prop_check.check(Image.open(p).convert('RGB'), prop_check.PROPS[pn])
            rec = {'image': p, 'test': tid, 'model': re.sub(r'_s\d+_\d+_?$', '', os.path.basename(p)[:-4]),
                   'seed': int(re.search(r'(?:^|_)s(\d+)_', os.path.basename(p)).group(1)), 'lead': 'prop:' + pn,
                   'verdict': v['result'], 'prop': v}
            with open(OUT, 'a', encoding='utf-8') as f: f.write(json.dumps(rec) + '\n')
            print(json.dumps({k: rec.get(k) for k in ('test', 'model', 'seed', 'lead', 'verdict')} | {'reason': v['reason'], 'paper_px': v['paper_px']}), flush=True)
        if a.cast_only: continue
        for lead in LEADS.get(tid[:2], []):  # t5 (anime style, no approved B/C characters) is judged by eye
            if (p, lead) in done: continue
            img = Image.open(p).convert('RGB')
            box, raw = bbox(img, lead)
            rec = {'image': p, 'test': tid, 'model': re.sub(r'_s\d+_\d+_?$', '', os.path.basename(p)[:-4]),
                   'seed': int(re.search(r'(?:^|_)s(\d+)_', os.path.basename(p)).group(1)), 'lead': lead, 'bbox_vlm': raw}
            if box is None:
                rec.update({'verdict': 'CHARACTER_MISSING'})
            else:
                sid = f'{a.prefix}__{tid}__{os.path.basename(p)[:-4]}'
                cmd = [PY, '-I', os.path.join(QA, 'run_qa.py'), p, '--lead', lead, '--bbox', ','.join(map(str, box)), '--shot-id', sid]
                if a.no_vlm: cmd.append('--no-vlm')
                r = subprocess.run(cmd, capture_output=True, text=True)
                rp = os.path.join(QA_OUT, f'{sid}__{lead}.json')
                if r.returncode or not os.path.exists(rp):
                    rec.update({'verdict': 'QA_ERROR', 'err': (r.stderr or r.stdout)[-800:]})
                else:
                    rec.update({'bbox': box, 'report': rp, **summarise(json.load(open(rp, encoding='utf-8')))})
            with open(OUT, 'a', encoding='utf-8') as f: f.write(json.dumps(rec) + '\n')
            print(json.dumps({k: rec.get(k) for k in ('test', 'model', 'seed', 'lead', 'verdict', 'check1', 'check3', 'check4', 'check5', 'check6')}), flush=True)
