r"""JAY-9 step 6: checks 1 (palette) and 3 (CLIP identity >= threshold) on the LoRA checkpoint test images (ckpt_test.py), on the CPU.
Plain background -> qa_lib.autocrop, exactly as run_qa.py does without --bbox. Checks 4-6 (vision model) run later with run_qa.py
when both cards are free; this is the first cut to rank checkpoints.
usage: python.exe -I score_ckpt.py --lead hollis [--out D:\studio_media\logs\lora\ckpt_scores_<lead>.jsonl]"""
import argparse, glob, json, os, re, sys
from collections import defaultdict
from PIL import Image
sys.path.insert(0, r'D:\youtube_channel\pipeline\continuity_qa')
import qa_lib as q  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument('--lead', required=True); ap.add_argument('--out')
a = ap.parse_args()
out = a.out or rf'D:\studio_media\logs\lora\ckpt_scores_{a.lead}.jsonl'
prof = json.load(open(rf'D:\youtube_channel\pipeline\continuity_qa\profiles\{a.lead}.json', encoding='utf-8'))
emb = q.Embedder('cpu'); R = q.reference_embeddings(emb, prof)[1]
agg = defaultdict(lambda: {'n': 0, 'c1': 0, 'c3': 0, 'both': 0, 'clip': []})
with open(out, 'w', encoding='utf-8') as fo:
    for p in sorted(glob.glob(rf'D:\studio_media\output\jay9_ckpt\{a.lead}\*\shot*_s*_.png')):
        ck = os.path.basename(os.path.dirname(p)); shot = int(re.search(r'shot(\d+)_', os.path.basename(p)).group(1))
        crop = q.autocrop(Image.open(p).convert('RGB'))
        e = {k: v[0] for k, v in emb.embed([crop]).items()}
        c1, c3 = q.check1(crop, prof), q.check3(e, R, prof)
        clip = c3['max_similarity']['clip-vit-l-14-laion2b']
        r = {'lead': a.lead, 'ckpt': ck, 'shot': shot, 'image': p, 'crop': crop.size, 'check1': c1['result'], 'dE76': c1.get('dE76'),
             'dhue': c1.get('dhue'), 'check3': c3['result'], 'clip': clip, 'dino': c3['max_similarity'].get('dinov2-base')}
        fo.write(json.dumps(r) + '\n')
        g = agg[ck]; g['n'] += 1; g['c1'] += c1['result'] in ('PASS', 'NOT_VISIBLE'); g['c3'] += c3['result'] == 'PASS'
        g['both'] += c1['result'] in ('PASS', 'NOT_VISIBLE') and c3['result'] == 'PASS'; g['clip'].append(clip)
order = lambda k: (k != 'none', k.replace('final', 'ws2-999999'))
print(f'| {a.lead} checkpoint | images | palette | identity | both | mean CLIP | min CLIP |')
for k in sorted(agg, key=order):
    g = agg[k]
    print(f"| {k} | {g['n']} | {g['c1']} | {g['c3']} | {g['both']} | {sum(g['clip']) / len(g['clip']):.3f} | {min(g['clip']):.3f} |")
