r"""JAY-168: preview metrics for Mosh LoRA checkpoints while training runs (owner asked on 11 Dec to use both GPUs).
No vision model here: Ollama qwen4 would spread over both cards and card 0 is training. For each keyframe:
  Mosh box = BiRefNet full-frame matte, split at the emptiest column in the middle 30-70 % of the width, right part;
  edge-peak rim diagnostic (continuity_qa edge_halo.measure) on that box; a 4x zoom strip of Mosh's top/left/right edge.
Writes one JSON line per image to <out>; the CLIP/palette part runs in ckpt_preview_clip.py (comfy env).
usage (musubi env, CUDA_VISIBLE_DEVICES=1): python.exe -I ckpt_preview_rim.py --out <jsonl> --zoom-dir <dir> <img> [<img> ...]"""
import argparse, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'continuity_qa'))
import edge_halo as eh  # noqa: E402
sys.path.insert(0, HERE)
from contact_defringe import points  # noqa: E402


HINTS = {'s700401': [793, 141, 551, 783], 's700403': [673, 78, 666, 850]}  # edge_halo.jsonl, 11 Dec (QA report boxes)


def mosh_box(model, img):
    a = eh.matte(model, img) > 0.5
    W = a.shape[1]
    cols = a.sum(0).astype(float)
    lo, hi = int(0.3 * W), int(0.7 * W)
    cut = lo + int(np.argmin(ndimage.uniform_filter1d(cols[lo:hi], 9)))
    r = a.copy(); r[:, :cut] = False
    lab, n = ndimage.label(r)
    if n == 0:
        return None
    r = lab == (np.argmax(ndimage.sum(r, lab, range(1, n + 1))) + 1)
    ys, xs = np.nonzero(r)
    return [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)], cut


def zoom(img, box, mask, out, R=40, Z=4, pad=24):
    """4x crops centred on the matte outline: top (ears), upper left/right (hood, shoulders), lower left/right (paws, tail).
    12 Dec fix: the first version used the box corners and mostly cropped the background."""
    ox, oy = max(0, box[0] - pad), max(0, box[1] - pad)   # same crop origin as edge_halo.measure
    T = 2 * R * Z
    pts = points(mask)
    sh = Image.new('RGB', (len(pts) * (T + 6), T), 'white')
    for i, (cy, cx) in enumerate(pts):
        cx, cy = int(cx) + ox, int(cy) + oy
        sh.paste(img.crop((cx - R, cy - R, cx + R, cy + R)).resize((T, T), Image.NEAREST), (i * (T + 6), 0))
    sh.save(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--zoom-dir', required=True)
    ap.add_argument('--scores', default='', help='score_images.py jsonl: use the QA Mosh box of each image (12 Dec: fixed boxes caught Hollis when the layout moved)')
    ap.add_argument('imgs', nargs='+'); a = ap.parse_args()
    qa = {}
    if a.scores and os.path.exists(a.scores):
        for l in open(a.scores, encoding='utf-8'):
            r = json.loads(l) if l.strip() else {}
            if r.get('lead') == 'mosh' and r.get('bbox'):
                qa[os.path.basename(r['image'])] = r['bbox']
    os.makedirs(a.zoom_dir, exist_ok=True)
    model = eh.load()
    with open(a.out, 'a', encoding='utf-8') as f:
        for p in a.imgs:
            img = Image.open(p).convert('RGB')
            # the two leads overlap in x on s700401, so a column split fails there: use the Mosh box from the Continuity QA
            # report of the production-LoRA keyframe with the same seed (same prompt and seed keep the layout)
            hint = qa.get(os.path.basename(p))
            if a.scores and not hint:
                f.write(json.dumps({'image': p, 'error': 'no QA box'}) + '\n'); continue
            hint = hint or next((v for k, v in HINTS.items() if k in os.path.basename(p)), None)
            mb = (hint, None) if hint else mosh_box(model, img)
            rec = {'image': p, 'box_from': 'qa' if a.scores else 'hint'}
            if mb:
                box, cut = mb
                res, dbg = eh.measure(model, img, tuple(box))
                z = os.path.join(a.zoom_dir, os.path.basename(p)[:-4] + '_mosh_edge4x.png')
                zoom(img, box, dbg[1], z)
                rec.update({'mosh_box': box, 'split_col': cut, 'rim_peak': (res or {}).get('rim_peak'), 'zoom': z})
            f.write(json.dumps(rec) + '\n'); f.flush()
            print(json.dumps(rec), flush=True)


if __name__ == '__main__':
    main()
