r"""JAY-168 (Art Director comment faa5362a, 13 Dec 2026): keyframe review packet, 4x edge crops per character.
Keyframe review rule, both leads, every keyframe: render 4 seeds, run full Continuity QA (score_images.py, includes H-M4b),
then this script. The Art Director approves only a seed that is clean at 4x and passes QA.

For every image and every lead with a QA box in the score_images.py jsonl:
  BiRefNet matte + edge-peak rim number (continuity_qa edge_halo.measure, advisory, for comparison only);
  one row: the whole character, then 7 crops at 4x (nearest neighbour) centred on the matte outline:
    top (ears / head), upper left + right (hood, head, shoulders), mid left + right (sleeves, cuffs, hands),
    low left + right (tail, feet);
  a label with the QA verdict, failing checks and items, advisory answers (e.g. M-O2d) and the rim number.
Writes <out-dir>\<image>_packet.png (one sheet per image) and <out-dir>\packet.jsonl. Nothing is overwritten except
an earlier packet of the same image.
usage (musubi env; BiRefNet runs on CUDA_VISIBLE_DEVICES, or CPU):
  D:\studio_media\envs\musubi\Scripts\python.exe -I keyframe_packet.py --scores <score_images jsonl> --out-dir <dir> [<img> ...]
  (no images given = every image in the scores file)"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'continuity_qa'))
import edge_halo as eh  # noqa: E402

R, Z = 40, 4          # 80 px source window -> 320 px tile
T = 2 * R * Z
GAP, LABEL_H = 6, 54
CLEAN_REF = 0.42      # rim of the clean keyframe s700306 (JAY-168), for reading the number only; not a limit
BANDS = (('top', None), ('upper', (0.0, 0.45)), ('mid', (0.45, 0.72)), ('low', (0.72, 1.0)))


def edge_points(m):
    """[(name, y, x)] on the outline of mask m: the top point, then the leftmost and rightmost outline point in each
    height band (upper/mid/low share of the character's height)."""
    edge = m & ~ndimage.binary_erosion(m)
    ys, xs = np.nonzero(edge)
    if not len(ys):
        return []
    y0, y1 = ys.min(), ys.max()
    out = [('top', int(y0), int(np.median(xs[ys == y0])))]
    for name, rng in BANDS[1:]:
        sel = (ys >= y0 + rng[0] * (y1 - y0)) & (ys <= y0 + rng[1] * (y1 - y0))
        if not sel.any():
            continue
        a, b = ys[sel], xs[sel]
        out.append((name + '_L', int(np.median(a[b == b.min()])), int(b.min())))
        out.append((name + '_R', int(np.median(a[b == b.max()])), int(b.max())))
    return out


def report_extras(path):
    """Failing items and advisory answers from the per-shot Continuity QA report (if it exists)."""
    try:
        rep = json.load(open(path, encoding='utf-8'))
    except Exception:
        return {}, {}
    fails, adv = {}, {}
    for fr in rep.get('frames', []):
        for c, v in (fr.get('checks') or {}).items():
            bad = [k for k, x in (v.get('questions') or {}).items() if x in ('fail', 'review', 'missing')]
            if bad:
                fails[c] = sorted(set(fails.get(c, [])) | set(bad))
            if c in ('check5', 'check6'):   # one-detail questions with role "advisory" (check 4 has its own advisory dict)
                for k, x in (v.get('advisory') or {}).items():
                    adv[k] = x.get('verdict')
    return fails, adv


def row(crop, mask, label):
    pts = edge_points(mask)
    full = crop.copy()
    full.thumbnail((T, T))
    W = T + GAP + len(pts) * (T + GAP)
    im = Image.new('RGB', (W, LABEL_H + T + 16), 'white')
    d = ImageDraw.Draw(im)
    for i, line in enumerate(label):
        d.text((4, 2 + 13 * i), line, fill='black')
    im.paste(full, ((T - full.width) // 2, LABEL_H))
    for i, (name, y, x) in enumerate(pts):
        X = T + GAP + i * (T + GAP)
        im.paste(crop.crop((x - R, y - R, x + R, y + R)).resize((T, T), Image.NEAREST), (X, LABEL_H))
        d.text((X + 2, LABEL_H + T + 2), name, fill='black')
    return im, [p[0] for p in pts]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scores', required=True, help='score_images.py jsonl (one line per image and lead, with bbox)')
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('imgs', nargs='*')
    a = ap.parse_args()
    recs = {}
    for l in open(a.scores, encoding='utf-8'):
        r = json.loads(l) if l.strip() else {}
        if r.get('image') and r.get('lead'):
            recs.setdefault(os.path.normcase(r['image']), {})[r['lead']] = r   # later lines replace earlier re-runs
    by_base = {os.path.basename(k): v for k, v in recs.items()}
    imgs = a.imgs or [v[next(iter(v))]['image'] for v in recs.values()]
    os.makedirs(a.out_dir, exist_ok=True)
    model = eh.load()
    with open(os.path.join(a.out_dir, 'packet.jsonl'), 'a', encoding='utf-8') as f:
        for p in imgs:
            leads = recs.get(os.path.normcase(p)) or by_base.get(os.path.basename(p)) or {}
            img = Image.open(p).convert('RGB')
            rows, rec = [], {'image': p, 'leads': {}}
            for lead in sorted(leads):
                s = leads[lead]
                if not s.get('bbox'):
                    rec['leads'][lead] = {'error': 'no QA box'}
                    continue
                res, dbg = eh.measure(model, img, tuple(s['bbox']))
                if not dbg:
                    rec['leads'][lead] = {'error': 'no matte'}
                    continue
                crop, mask = dbg
                fails, adv = report_extras(s.get('report', ''))
                rim = (res or {}).get('rim_peak') or {}
                rim_mean = rim.get('mean') if isinstance(rim, dict) else rim
                checks = {c: s.get(c) for c in ('check1', 'check3', 'check4', 'check5', 'check6')}
                label = [f"{lead.upper()}  QA {s.get('verdict')}   " + '  '.join(f"{c[-1]}:{v}" for c, v in checks.items())
                         + f"   identity CLIP {s.get('c3_clip')}",
                         'failing items: ' + ('; '.join(f'{c}: {", ".join(v)}' for c, v in fails.items()) or 'none')
                         + ('   advisory (not gating): ' + ', '.join(f'{k}={v}' for k, v in adv.items()) if adv else ''),
                         f"rim (edge peak, comparison only): {rim_mean}   clean reference {CLEAN_REF}   - judge the crops by eye"]
                im, names = row(crop, mask, label)
                rows.append(im)
                rec['leads'][lead] = {'verdict': s.get('verdict'), 'checks': checks, 'fails': fails, 'advisory': adv,
                                      'clip': s.get('c3_clip'), 'rim_peak': rim, 'crops': names, 'bbox': s['bbox']}
            if rows:
                W = max(r.width for r in rows)
                sheet = Image.new('RGB', (W, 22 + sum(r.height + 8 for r in rows)), 'white')
                ImageDraw.Draw(sheet).text((4, 4), os.path.basename(p) + '   (crops at 4x, nearest neighbour)', fill='black')
                y = 22
                for r in rows:
                    sheet.paste(r, (0, y)); y += r.height + 8
                out = os.path.join(a.out_dir, os.path.basename(p)[:-4] + '_packet.png')
                sheet.save(out)
                rec['sheet'] = out
            f.write(json.dumps(rec) + '\n'); f.flush()
            print(json.dumps({'image': p, 'sheet': rec.get('sheet'),
                              'leads': {k: v.get('verdict', v.get('error')) for k, v in rec['leads'].items()}}), flush=True)


if __name__ == '__main__':
    main()
