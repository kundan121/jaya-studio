r"""JAY-9 (11 Dec 2026) TEST ONLY, nothing in the live QA changes: does a zoomed tail crop fix the H-M3d ring count?
In the 1664x896 two-character clips the vision model answered "3" on every Hollis frame; by eye the tail has about 5
dark rings (Bible range 4-6). Here, per frame: (1) the vision model gives a box around the tail inside Hollis's crop,
(2) that box is cut out with 15 % padding and enlarged to 768 px on the long side, (3) the H-M3d question, word for word,
is asked on the enlarged crop. Results are compared with the answer from the full crop.
usage: python.exe -I tail_zoom_test.py <scores.jsonl> <out.jsonl> [--lead hollis] [--save DIR]"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import vlm  # noqa: E402
import gpu_release  # noqa: E402
import atexit  # noqa: E402
from PIL import Image  # noqa: E402
atexit.register(gpu_release.ollama_unload, [vlm.MODEL], why='tail_zoom_test.py')

_qj = json.load(open(os.path.join(HERE, 'questions', 'hollis.json'), encoding='utf-8'))
Q = {x['id']: x for x in _qj['check5'] + _qj['check6']}
COUNT_Q = Q['H-M3d']['q']
WHO = 'a tall slim cat woman with tan fur, a green cardigan and black trousers'
BOX = {'type': 'object', 'properties': {'present': {'type': 'boolean'}, **{k: {'type': 'integer', 'minimum': 0, 'maximum': 1000}
       for k in ('x0', 'y0', 'x1', 'y1')}}, 'required': ['present', 'x0', 'y0', 'x1', 'y1']}
CNT = {'type': 'object', 'properties': {'why': {'type': 'string'}, 'answer': {'type': 'string', 'enum': [str(k) for k in range(13)]}},
       'required': ['why', 'answer']}


def tail_crop(img):
    a, _ = vlm.ask(img, f'This image shows {WHO}, an original cartoon character. Give the tightest box around her whole TAIL '
                        f'only (from where it leaves the body to its end), on a 0-1000 scale (x0,y0 top-left, x1,y1 bottom-right). '
                        f'Say whether the tail is present.', BOX)
    if not a.get('present'):
        return None, a
    W, H = img.size
    x0, y0, x1, y1 = (a['x0'] / 1000 * W, a['y0'] / 1000 * H, a['x1'] / 1000 * W, a['y1'] / 1000 * H)
    px, py = 0.15 * (x1 - x0), 0.15 * (y1 - y0)
    c = img.crop((max(0, int(x0 - px)), max(0, int(y0 - py)), min(W, int(x1 + px)), min(H, int(y1 + py))))
    s = 768 / max(c.size)
    return c.resize((max(1, int(c.width * s)), max(1, int(c.height * s))), Image.LANCZOS), a


ap = argparse.ArgumentParser(); ap.add_argument('scores'); ap.add_argument('out'); ap.add_argument('--lead', default='hollis')
ap.add_argument('--save', default=''); a = ap.parse_args()
recs = [json.loads(l) for l in open(a.scores, encoding='utf-8') if l.strip()]
recs = [r for r in recs if r['lead'] == a.lead]
if a.save: os.makedirs(a.save, exist_ok=True)
with open(a.out, 'w', encoding='utf-8') as fo:
    for r in recs:
        rep = json.load(open(r['report'], encoding='utf-8'))['frames'][0]['checks'].get('check6', {})
        before = (rep.get('answers') or {}).get('H-M3d', {}).get('answer')
        x, y, w, h = r['bbox']
        crop = Image.open(r['image']).convert('RGB').crop((x, y, x + w, y + h))
        z, box = tail_crop(crop)
        if z is None:
            o = {'image': r['image'], 'before': before, 'zoom': None, 'box': box}
        else:
            if a.save: z.save(os.path.join(a.save, os.path.basename(r['image'])))
            ans, _ = vlm.ask(z, f'This is a close-up of the tail of {WHO}, an original cartoon character. Look closely and answer '
                                f'strictly from what is visible. {COUNT_Q} Give a short reason, then the number.', CNT)
            o = {'image': r['image'], 'before': before, 'zoom': ans['answer'], 'why': ans['why'], 'box': box,
                 'zoom_pass': 4 <= int(ans['answer']) <= 6}
        fo.write(json.dumps(o) + '\n'); fo.flush()
        print(os.path.basename(r['image']), 'before', before, 'zoom', o['zoom'], flush=True)
