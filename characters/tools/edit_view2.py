r"""Qwen-Image-Edit-2511 view/expression edit, pass 2 (JAY-16). Run with D:\studio_media\envs\comfy\python.exe.
usage: edit_view2.py <who> <tag> "<instruction>" [--port 8188] [--seed N] [--src pick|head|full|<path>] [--neg TEXT]

Same workflow as edit_view.py (kept untouched while a re-roll job still calls it) plus:
  --src   source image. pick = approved pick (default); head / full = characters/<who>/refs/<who>_{head,full}_ref.png
          (derived from the pick by mk_refs.py); or any png path.
  --neg   negative prompt (default adds 'text, letters, oversaturated' to stop glyph mouths and neon colours).
Output: characters/<who>/sheets/<who>_<tag>_s<seed>.png; one JSON line per take in sheets/log.jsonl with seed + settings.
"""
import argparse
import glob
import json
import os
import random
import shutil
import sys
import time
import urllib.request
import uuid

ap = argparse.ArgumentParser()
ap.add_argument("who")
ap.add_argument("tag")
ap.add_argument("instr")
ap.add_argument("--port", type=int, default=8188)
ap.add_argument("--seed", type=int, default=None)
ap.add_argument("--src", default="pick")
ap.add_argument("--neg", default="blurry, text, letters, writing, watermark, extra limbs, deformed hands, different outfit, different colours, oversaturated, neon")
ap.add_argument("--steps", type=int, default=20)
ap.add_argument("--cfg", type=float, default=2.5)
ap.add_argument("--denoise", type=float, default=1.0, help="<1.0 starts from the source latent, so framing/head size stay anchored")
a = ap.parse_args()

BASE = f"http://127.0.0.1:{a.port}"
D = rf"D:\youtube_channel\characters\{a.who}"
os.makedirs(D + r"\sheets", exist_ok=True)
if a.src == "pick":
    src = glob.glob(D + r"\approved_pick\*.png")[0]
elif a.src == "master":  # 1 Dec 2026: Hollis's stripe-free master (the pick with the stripes removed), master_nostripes/
    src = glob.glob(D + r"\master_nostripes\*.png")[0]
elif a.src in ("head", "full", "land"):
    src = rf"{D}\refs\{a.who}_{a.src}_ref.png"
else:
    src = a.src
if not os.path.exists(src):
    sys.exit(f"source not found: {src}")
fn = f"{a.who}_ref.png" if a.src == "pick" else f"{a.who}_{a.src}_ref.png"


def http(path, data=None):
    req = urllib.request.Request(BASE + path, data=None if data is None else json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


bd = uuid.uuid4().hex
body = (f'--{bd}\r\nContent-Disposition: form-data; name="image"; filename="{fn}"\r\nContent-Type: image/png\r\n\r\n').encode() + open(src, "rb").read() + f'\r\n--{bd}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{bd}--\r\n'.encode()
urllib.request.urlopen(urllib.request.Request(BASE + "/upload/image", data=body, headers={"Content-Type": f"multipart/form-data; boundary={bd}"}))
seed = a.seed or random.randrange(1, 2**31)
wf = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2511_fp8mixed.safetensors", "weight_dtype": "default"}},
    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image"}},
    "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
    "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
    "5": {"class_type": "LoadImage", "inputs": {"image": fn}},
    "6": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["2", 0], "prompt": a.instr, "vae": ["3", 0], "image1": ["5", 0]}},
    "7": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["2", 0], "prompt": a.neg, "vae": ["3", 0], "image1": ["5", 0]}},
    "8": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
    "9": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "seed": seed, "steps": a.steps, "cfg": a.cfg, "sampler_name": "euler", "scheduler": "simple", "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["8", 0], "denoise": a.denoise}},
    "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
    "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": f"e2_{a.who}_{a.tag}"}},
}
pid = http("/prompt", {"prompt": wf})["prompt_id"]
while True:
    h = http("/history/" + pid)
    if pid in h:
        break
    time.sleep(3)
if h[pid]["status"].get("status_str") != "success":
    print(json.dumps(h[pid]["status"])[:1500])
    sys.exit(1)
im = h[pid]["outputs"]["11"]["images"][0]
s = rf"D:\studio_media\output\gpu{a.port - 8188}\{im['filename']}"
name = f"{a.who}_{a.tag}_s{seed}.png"
shutil.copy(s, rf"{D}\sheets\{name}")
with open(rf"{D}\sheets\log.jsonl", "a", encoding="utf-8") as lg:
    lg.write(json.dumps(dict(file=name, seed=seed, model="qwen_image_edit_2511_fp8mixed", steps=a.steps, cfg=a.cfg, denoise=a.denoise, sampler="euler/simple", source=os.path.basename(src), instruction=a.instr, negative=a.neg, port=a.port, tool="edit_view2")) + "\n")
print(name)
