r"""JAY-79: upscale a picked master plate 2x and lock it (shot list JAY-77 rev 1, section 6, plate rule 1 and 3).

Upscale: Real-ESRGAN animevideov3 x4 (licence_register: BSD-3-Clause, approved per plan) through ComfyUI
(UpscaleModelLoader + ImageUpscaleWithModel), then Lanczos down to exactly 2x the native render. The keyframe reference is the
2x master scaled back to native size (Lanczos), so every reference comes from the one locked file.
Lock: D:\studio_media\sets\<plate>_v1.png (2x master) + <plate>_v1_ref.png (native reference), entry in
D:\studio_media\sets\plates.json (seed, source take, sha256s) and a row in D:\youtube_channel\asset_register.csv.
A locked plate is never overwritten: if <plate>_v1.png exists the script stops (a change is a new version with a reason).
usage: python.exe -I plate_lock.py --plate HALL-1 --src <picked png> --seed 790102 [--version v1] [--parent HALL-1] [--reason TEXT]
       [--port 8190]
"""
import argparse, csv, datetime, hashlib, json, os, shutil, time, urllib.request, uuid
from PIL import Image

SETS = r'D:\studio_media\sets'
REG = r'D:\youtube_channel\asset_register.csv'
INPUT = r'D:\studio_media\comfyui\input'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def comfy_upscale(src, port):
    os.makedirs(os.path.join(INPUT, 'jay79', 'up'), exist_ok=True)
    name = 'jay79/up/' + os.path.basename(src)
    shutil.copy2(src, os.path.join(INPUT, *name.split('/')))
    pfx = 'jay79_plates_up/' + os.path.basename(src)[:-4]
    g = {'1': {'class_type': 'LoadImage', 'inputs': {'image': name}},
         '2': {'class_type': 'UpscaleModelLoader', 'inputs': {'model_name': 'realesr-animevideov3.pth'}},
         '3': {'class_type': 'ImageUpscaleWithModel', 'inputs': {'upscale_model': ['2', 0], 'image': ['1', 0]}},
         '9': {'class_type': 'SaveImage', 'inputs': {'images': ['3', 0], 'filename_prefix': pfx}}}
    base = f'http://127.0.0.1:{port}'
    req = urllib.request.Request(base + '/prompt', json.dumps({'prompt': g, 'client_id': str(uuid.uuid4())}).encode(),
                                 {'Content-Type': 'application/json'})
    pid = json.load(urllib.request.urlopen(req))['prompt_id']
    for _ in range(600):
        time.sleep(2)
        h = json.load(urllib.request.urlopen(f'{base}/history/{pid}'))
        if pid in h and h[pid].get('outputs'):
            im = h[pid]['outputs']['9']['images'][0]
            return os.path.join(rf'D:\studio_media\output\mr{port}', im['subfolder'], im['filename']), g
        if pid in h and h[pid].get('status', {}).get('status_str') == 'error':
            raise SystemExit('upscale failed: ' + json.dumps(h[pid]['status'])[:800])
    raise SystemExit('upscale timed out')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--plate', required=True); ap.add_argument('--src', required=True); ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--version', default='v1'); ap.add_argument('--port', type=int, default=8190)
    ap.add_argument('--parent', default='', help='state plates: the master plate id this was edited from')
    ap.add_argument('--reason', default='', help='why this plate/version exists')
    ap.add_argument('--native-only', action='store_true', help='state plates: no upscale, lock the native edit and its 2x upscale')
    ap.add_argument('--crop-of', default='', help='derived framing: crop of this locked plate master (plate rule 1: every crop comes from the master)')
    ap.add_argument('--box', default='', help='x0,y0,x1,y1 on the 2x master for --crop-of (9:16)')
    a = ap.parse_args()
    os.makedirs(SETS, exist_ok=True)
    if a.crop_of:
        pj = os.path.join(SETS, 'plates.json'); allp = json.load(open(pj, encoding='utf-8'))
        par = allp[a.crop_of]
        if sha(par['master_path']) != par['master_sha256']:
            raise SystemExit('parent master sha256 mismatch')
        master = os.path.join(SETS, f'{a.plate}_{a.version}.png'); ref = os.path.join(SETS, f'{a.plate}_{a.version}_ref.png')
        if os.path.exists(master) or a.plate in allp:
            raise SystemExit(f'{a.plate} already locked')
        box = tuple(int(v) for v in a.box.split(','))
        crop = Image.open(par['master_path']).convert('RGB').crop(box); crop.save(master, optimize=True)
        w, h = par['ref_size']; crop.resize((w, h), Image.LANCZOS).save(ref, optimize=True)
        ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        allp[a.plate] = {'plate': a.plate, 'version': a.version, 'seed': par['seed'], 'source': par['master_path'], 'source_sha256': par['master_sha256'],
                         'crop_box_on_master': list(box), 'master_path': master, 'master_sha256': sha(master), 'master_size': list(crop.size),
                         'ref_path': ref, 'ref_sha256': sha(ref), 'ref_size': [w, h], 'parent': a.crop_of, 'reason': a.reason,
                         'locked_utc': ts, 'task': 'JAY-79'}
        json.dump(allp, open(pj, 'w', encoding='utf-8'), indent=1)
        with open(REG, 'a', newline='', encoding='utf-8') as f:
            wr = csv.writer(f)
            for kind, p in (('set_plate_crop', master), ('set_plate_ref', ref)):
                wr.writerow([f'plate:e05:{a.plate}:{a.version}' + ('' if kind == 'set_plate_crop' else ':ref'), kind, 'set', a.version, 'locked', p, sha(p),
                             os.path.getsize(p), ts, 'pipeline/keyframes/plate_lock.py --crop-of (JAY-79)',
                             'Qwen-Image: Apache-2.0; Real-ESRGAN: BSD-3-Clause (licence_register.csv)', 'no',
                             f'crop {list(box)} of plate {a.crop_of} master ({par["master_sha256"][:12]}); {a.reason}'])
        print(json.dumps({'plate': a.plate, 'master_sha256': sha(master), 'ref_sha256': sha(ref)}))
        raise SystemExit
    master = os.path.join(SETS, f'{a.plate}_{a.version}.png'); ref = os.path.join(SETS, f'{a.plate}_{a.version}_ref.png')
    if os.path.exists(master) or os.path.exists(ref):
        raise SystemExit(f'{master} is already locked; a change is a new version with a reason')
    src = Image.open(a.src).convert('RGB'); w, h = src.size
    up_path, g = comfy_upscale(a.src, a.port)
    up = Image.open(up_path).convert('RGB').resize((2 * w, 2 * h), Image.LANCZOS)
    up.save(master, optimize=True)
    up.resize((w, h), Image.LANCZOS).save(ref, optimize=True)
    rec = {'plate': a.plate, 'version': a.version, 'seed': a.seed, 'source': a.src, 'source_sha256': sha(a.src),
           'master_path': master, 'master_sha256': sha(master), 'master_size': [2 * w, 2 * h],
           'ref_path': ref, 'ref_sha256': sha(ref), 'ref_size': [w, h], 'parent': a.parent, 'reason': a.reason,
           'upscaler': 'realesr-animevideov3.pth x4 -> Lanczos to 2x', 'upscale_workflow': g,
           'locked_utc': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), 'task': 'JAY-79'}
    pj = os.path.join(SETS, 'plates.json')
    allp = json.load(open(pj, encoding='utf-8')) if os.path.exists(pj) else {}
    key = a.plate if a.version == 'v1' else f'{a.plate}@{a.version}'
    if key in allp:
        raise SystemExit(f'{key} already in plates.json')
    allp[key] = rec
    json.dump(allp, open(pj, 'w', encoding='utf-8'), indent=1)
    model = 'Qwen-Image-Edit-2511 (state edit of the master, props only)' if a.parent else 'Qwen-Image-2512 fp8 (50 steps, CFG 4)'
    with open(REG, 'a', newline='', encoding='utf-8') as f:
        wr = csv.writer(f)
        for kind, p in (('set_plate_master_2x', master), ('set_plate_ref', ref)):
            wr.writerow([f'plate:e05:{a.plate}:{a.version}' + ('' if kind.endswith('2x') else ':ref'), kind, 'set', a.version, 'locked', p, sha(p),
                         os.path.getsize(p), rec['locked_utc'], 'pipeline/keyframes/e05_plates.py + plate_lock.py (JAY-79)',
                         'Qwen-Image / Qwen-Image-Edit-2511: Apache-2.0; Real-ESRGAN: BSD-3-Clause (licence_register.csv)', 'no',
                         f'{model}; seed {a.seed}; source {a.src}' + (f'; parent {a.parent}' if a.parent else '') + (f'; {a.reason}' if a.reason else '')])
    print(json.dumps({k: rec[k] for k in ('plate', 'version', 'master_path', 'master_sha256', 'ref_sha256')}))
