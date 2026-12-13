"""Concept generator for Channel A leads (JAY-16). Run with D:\studio_media\envs\comfy\python.exe.
usage: gen_concepts.py <hollis|mosh> <count> --port 8188 [--start 0]
Painterly (style C, user-chosen) batch. Model: Qwen-Image fp8 (Apache-2.0, licence register). Logs seed+settings per take to concepts/log.jsonl.
"""
import json, sys, time, urllib.request, shutil, os, random, argparse, glob
ap = argparse.ArgumentParser()
ap.add_argument('who'); ap.add_argument('count', type=int)
ap.add_argument('--port', type=int, default=8188); ap.add_argument('--start', type=int, default=0)
a = ap.parse_args()
BASE = f'http://127.0.0.1:{a.port}'
OUT = rf'D:\youtube_channel\characters\{a.who}\concepts_painterly'
STYLE = ("character design reference, single character, full body, standing front view, plain light grey background, "
         "painterly 2D animated feature style, rich colour and textured brush shading, soft dramatic lighting, detailed fur and fabric folds, no text, adult character")
NEG = "blurry, text, watermark, logo, multiple characters, photo, 3d render, child, toy, extra limbs, deformed hands, patterned background, black background"
if a.who == 'hollis':
    base = "an anthropomorphic adult female cat, {fur} fur fur with no stripes or patches, tall upright posture, long straight tail, tall pointed ears, {build}, wearing a solid {cardi} cardigan over a plain white collared shirt, {extra}, calm precise expression"
    fur = ['oatmeal beige', 'sand', 'warm cream-tan', 'pale biscuit']
    cardi = ['sage green', 'deep plum', 'dusty teal', 'burgundy', 'navy blue', 'forest green']
    build = ['slim tall body with a head one third of body height', 'slim tall body, large head about 1/3 of height, vertical triangle shapes',
             'elegant tall narrow body, big head', 'tall narrow body, head 1/4 of height']
    extra = ['round glasses-free face, small pink nose', 'neat bob of fur on the head', 'holding a small label maker', 'hands folded in front', 'tidy posture, arms at sides']
else:
    base = "an anthropomorphic adult male raccoon, {fur} fur, black eye mask, big striped tail with exactly four dark rings, {build}, wearing an oversized solid {cardi} hoodie with sleeves pushed up, no logo no print, {extra}, cheeky warm grin"
    fur = ['warm grey', 'medium grey', 'cool light grey', 'grey-brown']
    cardi = ['mustard yellow', 'teal', 'burnt orange', 'rust red', 'mustard', 'bright teal']
    build = ['round chunky body, circles shape language, head one third of height', 'round chubby body with big round head, short legs',
             'wide round body, big head, thick short limbs', 'pear-shaped chunky body, large round head']
    extra = ['small pot belly', 'holding a snack', 'hands on hips', 'relaxed slouch with a smirk', 'arms at sides']
def http(path, data=None):
    req = urllib.request.Request(BASE + path, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))
rng = random.Random(5000 + (0 if a.who == 'hollis' else 7))
for i in range(a.start + a.count):
    pick = dict(fur=rng.choice(fur), cardi=rng.choice(cardi), build=rng.choice(build), extra=rng.choice(extra))
    seed = rng.randrange(1, 2**31)
    if i < a.start: continue
    prompt = base.format(**pick) + ", " + STYLE
    wf = {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_fp8_e4m3fn.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['2', 0]}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 928, 'height': 1152, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 20, 'cfg': 2.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
     '10': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'c_{a.who}_{i:03d}'}}}
    pid = http('/prompt', {'prompt': wf})['prompt_id']
    while True:
        h = http('/history/' + pid)
        if pid in h: break
        time.sleep(3)
    imgs = h[pid]['outputs']['10']['images']
    src = rf"D:\studio_media\output\gpu{a.port-8188}\{imgs[0]['filename']}"
    name = f'{a.who}_c{i:03d}_s{seed}.png'
    shutil.copy(src, os.path.join(OUT, name))
    with open(os.path.join(OUT, 'log.jsonl'), 'a') as f:
        f.write(json.dumps(dict(file=name, seed=seed, model='qwen_image_fp8_e4m3fn', steps=20, cfg=2.5, sampler='euler/simple', size='928x1152', prompt=prompt, negative=NEG, port=a.port)) + '\n')
    print(name, flush=True)
