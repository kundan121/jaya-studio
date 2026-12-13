r"""JAY-168: check 3 (CLIP identity, v1.0 Mosh profile) and check 1 (palette) on the Mosh box found by ckpt_preview_rim.py.
Preview only (no vision-model items); the full QA (score_images.py) runs on the chosen checkpoint when card 0 is free.
usage (comfy env, CUDA_VISIBLE_DEVICES=1): python.exe -I ckpt_preview_clip.py <rim.jsonl> <out.jsonl>"""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
QA = os.path.join(HERE, '..', 'continuity_qa'); sys.path.insert(0, QA)
import qa_lib as q  # noqa: E402

rim_p, out_p = sys.argv[1:3]
done = set()
if os.path.exists(out_p):
    done = {json.loads(l)['image'] for l in open(out_p, encoding='utf-8') if l.strip()}
rows = [json.loads(l) for l in open(rim_p, encoding='utf-8') if l.strip()]
rows = [r for r in rows if r.get('mosh_box') and r['image'] not in done]
if not rows:
    sys.exit(0)
prof = json.load(open(os.path.join(QA, 'profiles', 'mosh.json'), encoding='utf-8'))
emb = q.Embedder(); _, R = q.reference_embeddings(emb, prof)
with open(out_p, 'a', encoding='utf-8') as f:
    for r in rows:
        x, y, w, h = r['mosh_box']; pad = 12
        img = Image.open(r['image']).convert('RGB')
        crop = img.crop((max(0, x - pad), max(0, y - pad), min(img.width, x + w + pad), min(img.height, y + h + pad)))
        e = {k: v[0] for k, v in emb.embed([crop]).items()}
        c3, c1 = q.check3(e, R, prof), q.check1(crop, prof)
        rec = {**r, 'check3': c3['result'], 'clip': c3['max_similarity'], 'check1': c1['result'], 'dE76': c1.get('dE76')}
        f.write(json.dumps(rec) + '\n'); f.flush()
        print(os.path.basename(r['image']), rec['check3'], rec['clip'], rec['check1'], rec['dE76'], r['rim_peak'], flush=True)
