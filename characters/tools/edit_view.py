"""Qwen-Image-Edit-2511 view/expression edit (JAY-16). Run with D:\studio_media\envs\comfy\python.exe.
usage: edit_view.py <who> <tag> "<instruction>" [--port 8188] [--seed N]
Source = approved_pick png. Logs seed+settings to characters/<who>/sheets/log.jsonl"""
import json, sys, time, urllib.request, shutil, os, random, argparse, glob
ap = argparse.ArgumentParser()
ap.add_argument('who'); ap.add_argument('tag'); ap.add_argument('instr')
ap.add_argument('--port', type=int, default=8188); ap.add_argument('--seed', type=int, default=None)
a = ap.parse_args()
BASE = f'http://127.0.0.1:{a.port}'
D = rf'D:\youtube_channel\characters\{a.who}'
os.makedirs(D + r'\sheets', exist_ok=True)
src = glob.glob(D + r'\approved_pick\*.png')[0]
inp = rf'D:\studio_media\input_{a.port}'
def http(path, data=None):
    req = urllib.request.Request(BASE + path, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))
# upload
import mimetypes, uuid
bd = uuid.uuid4().hex; fn = f'{a.who}_ref.png'
body = (f'--{bd}\r\nContent-Disposition: form-data; name="image"; filename="{fn}"\r\nContent-Type: image/png\r\n\r\n').encode() + open(src,'rb').read() + f'\r\n--{bd}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{bd}--\r\n'.encode()
urllib.request.urlopen(urllib.request.Request(BASE+'/upload/image', data=body, headers={'Content-Type': f'multipart/form-data; boundary={bd}'}))
seed = a.seed or random.randrange(1, 2**31)
NEG = "blurry, text, watermark, extra limbs, deformed hands, different outfit, different colours"
wf = {
 '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_fp8mixed.safetensors', 'weight_dtype': 'default'}},
 '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image'}},
 '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
 '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.0}},
 '5': {'class_type': 'LoadImage', 'inputs': {'image': fn}},
 '6': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'prompt': a.instr, 'vae': ['3', 0], 'image1': ['5', 0]}},
 '7': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'prompt': NEG, 'vae': ['3', 0], 'image1': ['5', 0]}},
 '8': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['5', 0], 'vae': ['3', 0]}},
 '9': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 20, 'cfg': 2.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['6', 0], 'negative': ['7', 0], 'latent_image': ['8', 0], 'denoise': 1.0}},
 '10': {'class_type': 'VAEDecode', 'inputs': {'samples': ['9', 0], 'vae': ['3', 0]}},
 '11': {'class_type': 'SaveImage', 'inputs': {'images': ['10', 0], 'filename_prefix': f'e_{a.who}_{a.tag}'}}}
pid = http('/prompt', {'prompt': wf})['prompt_id']
while True:
    h = http('/history/' + pid)
    if pid in h: break
    time.sleep(3)
if h[pid]['status'].get('status_str') != 'success': print(json.dumps(h[pid]['status'])[:1500]); sys.exit(1)
im = h[pid]['outputs']['11']['images'][0]
s = rf"D:\studio_media\output\gpu{a.port-8188}\{im['filename']}"
name = f'{a.who}_{a.tag}_s{seed}.png'
shutil.copy(s, rf'{D}\sheets\{name}')
open(rf'{D}\sheets\log.jsonl','a').write(json.dumps(dict(file=name, seed=seed, model='qwen_image_edit_2511_fp8mixed', steps=20, cfg=2.5, sampler='euler/simple', source=os.path.basename(src), instruction=a.instr, negative=NEG, port=a.port))+'\n')
print(name)
