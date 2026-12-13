r"""JAY-9 (10 Dec 2026): PROVISIONAL checks 1 + 3 for the pi-H3 / H3 Flash FL2VA / LTX-2.5 comparison while the vision model
can't run (it needs both cards; card 1 trains the Mosh LoRA). Not a QA verdict: checks 4-6 are not run.
Fair by construction: every model gets the SAME crop per character, taken from the round-2 vision-model box on LTX frame 0
(the shared start keyframe), in relative coordinates, padded 8 %, used for all frames. Scored raw and after the same per-clip
L*a*b* grade as colour_matched_rescore.py (fit frame 0 -> start keyframe).
Run: D:\studio_media\envs\comfy\python.exe -I provisional_fixed_crop_score.py <out.jsonl>"""
import glob, json, os, re, sys
from collections import defaultdict
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa_lib as q  # noqa: E402
from colour_matched_rescore import KF, fit, apply  # noqa: E402

R2 = r'D:\studio_media\output\jay83_vframes'; H3 = r'C:\work\studio_media_r2\eval_h3\vframes'
MODELS = {'LTX-2.5 distilled': (R2, 'ltx25_distilled'), 'pi-H3 1.5 4-step': (H3, 'EVAL_PIH3_4step'),
          'H3 Flash first-frame': (H3, 'EVAL_H3_hyperflow_flash_fl2va_int8')}
LTX_WH = (1280, 704)
BOX = {'v1_i2v_hollis': {'hollis': (454, 0, 477, 704)},  # LTX frame-0 vision-model boxes, x,y,w,h at 1280x704
       'v3_two_chars': {'hollis': (295, 19, 362, 685), 'mosh': (599, 90, 376, 614)}}
PAD = 0.08


def crop_for(img, box):
    x, y, w, h = box
    sx, sy = img.width / LTX_WH[0], img.height / LTX_WH[1]
    px, py = w * PAD, h * PAD
    return img.crop((max(0, int((x - px) * sx)), max(0, int((y - py) * sy)),
                     min(img.width, int((x + w + px) * sx)), min(img.height, int((y + h + py) * sy))))


def main():
    out = sys.argv[1]
    prof = {k: json.load(open(os.path.join(HERE, 'profiles', f'{k}.json'), encoding='utf-8')) for k in ('hollis', 'mosh')}
    emb = q.Embedder('cpu')
    R = {k: q.reference_embeddings(emb, p)[1] for k, p in prof.items()}
    with open(out, 'w', encoding='utf-8') as fo:
        for label, (root, model) in MODELS.items():
            for test, leads in BOX.items():
                clips = defaultdict(list)
                for p in glob.glob(os.path.join(root, test, f'{model}_s*_*_.png')):
                    m = re.search(r'_s(\d+)_(\d+)_\.png$', p)
                    clips[int(m.group(1))].append((int(m.group(2)), p))
                for seed, frames in sorted(clips.items()):
                    frames.sort()
                    t = fit(Image.open(frames[0][1]), Image.open(KF[test]))
                    for fi, p in frames:
                        raw = Image.open(p).convert('RGB'); graded = apply(raw, t)
                        for lead, box in leads.items():
                            r = {'model': label, 'test': test, 'seed': seed, 'frame': fi, 'lead': lead, 'image': p}
                            for tag, img in (('raw', raw), ('cc', graded)):
                                c = crop_for(img, box)
                                e = {k: v[0] for k, v in emb.embed([c]).items()}
                                c1, c3 = q.check1(c, prof[lead]), q.check3(e, R[lead], prof[lead])
                                r[tag] = {'check1': c1['result'], 'dE76': c1.get('dE76'), 'check3': c3['result'],
                                          'clip': c3['max_similarity']['clip-vit-l-14-laion2b']}
                            fo.write(json.dumps(r) + '\n'); fo.flush()
                    print(label, test, seed, len(frames), flush=True)


if __name__ == '__main__':
    main()
