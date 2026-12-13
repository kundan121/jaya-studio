"""Style-direction test for Channel A leads (JAY-16). Run with D:\studio_media\envs\comfy\python.exe.
usage: gen_styletest.py <hollis|mosh> --port 8188
Same character description, 4 render styles x 2 seeds. Logs seed+settings to style_test/log.jsonl.
"""
import json, time, urllib.request, shutil, os, argparse
ap = argparse.ArgumentParser(); ap.add_argument('who'); ap.add_argument('--port', type=int, default=8188); a = ap.parse_args()
BASE = f'http://127.0.0.1:{a.port}'; OUT = r'D:\youtube_channel\characters\style_test'
CH = {'hollis': "an anthropomorphic adult female cat, oatmeal beige fur, no stripes, tall upright posture, long tail, tall pointed ears, slim tall body, wearing a solid burgundy cardigan over a white collared shirt, calm precise expression",
      'mosh': "an anthropomorphic adult male raccoon, medium grey fur, black eye mask, striped tail with four dark rings, round chunky body, wearing an oversized solid mustard yellow hoodie with sleeves pushed up, no logo, cheeky warm grin"}
ST = {'A_flat90s': "flat colour 2D cartoon, bold uniform black outline, no shading, minimal detail",
 'B_modern2D': "modern premium streaming animated series style, clean 2D cel shading with soft gradients, subtle rim light, slim confident line work, expressive eyes, fur texture hints, rich depth",
 'C_painterly': "painterly 2D animated feature style, rich colour and textured brush shading, dramatic soft lighting, detailed fur and fabric folds, cinematic",
 'D_stylised3D': "stylised 3D animated feature film look, soft studio lighting, detailed fur strands and knit fabric texture, subsurface scattering, appealing proportions"}
TAIL = ", character design reference, single character, full body, standing front view, plain light grey background, no text, adult character"
NEG = "blurry, text, watermark, logo, multiple characters, photo, child, toy, extra limbs, deformed hands"
def http(p, d=None):
    r = urllib.request.Request(BASE + p, data=None if d is None else json.dumps(d).encode(), headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=60))
for sk, sv in ST.items():
  for seed in (1111, 2222):
    prompt = CH[a.who] + ", " + sv + TAIL
    wf = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_fp8_e4m3fn.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['2', 0]}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 928, 'height': 1152, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 20, 'cfg': 2.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
     '10': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'st_{a.who}_{sk}'}}}
    pid = http('/prompt', {'prompt': wf})['prompt_id']
    while True:
        h = http('/history/' + pid)
        if pid in h: break
        time.sleep(3)
    im = h[pid]['outputs']['10']['images'][0]
    name = f'{a.who}_{sk}_s{seed}.png'
    shutil.copy(rf"D:\studio_media\output\gpu{a.port-8188}\{im['filename']}", os.path.join(OUT, name))
    open(os.path.join(OUT, 'log.jsonl'), 'a').write(json.dumps(dict(file=name, seed=seed, model='qwen_image_fp8_e4m3fn', steps=20, cfg=2.5, sampler='euler/simple', size='928x1152', prompt=prompt, negative=NEG, port=a.port)) + '\n')
    print(name, flush=True)
