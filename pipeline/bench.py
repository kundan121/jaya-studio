"""ComfyUI benchmark runner (JAY-14). Run with D:\\studio_media\\envs\\comfy\\python.exe.
usage: bench.py <tag> <job>[,<job>...] [--port 8188] [--seed 1]
jobs: sdxl, qwen, wan480, wan720 (Wan I2V needs D:\\studio_media\\output\\gpuN\\bench_start.png as input image)
Results appended to D:\\studio_media\\logs\\bench_results.jsonl
"""
import json, sys, time, threading, urllib.request, uuid, shutil, os, argparse
import psutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpu_release import released  # noqa: E402  (JAY-66)

ap = argparse.ArgumentParser()
ap.add_argument('tag'); ap.add_argument('jobs')
ap.add_argument('--port', type=int, default=8188); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--frames', type=int, default=81)
a = ap.parse_args()
BASE = f'http://127.0.0.1:{a.port}'
RES = r'D:\studio_media\logs\bench_results.jsonl'
PROMPT = ("a tired office worker in a green hoodie slips on a banana peel in a bright apartment hallway, "
          "flat colour 2D anime style, clean lineart, soft cel shading")
NEG = "blurry, low quality, text, watermark, extra limbs, deformed"

def http(path, data=None):
    req = urllib.request.Request(BASE + path, data=None if data is None else json.dumps(data).encode(),
                                 headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=60))

def sdxl():
    return {
     '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'Illustrious-XL-v0.1.safetensors'}},
     '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': PROMPT, 'clip': ['1', 1]}},
     '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['1', 1]}},
     '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': 1216, 'height': 704, 'batch_size': 1}},
     '5': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'seed': a.seed, 'steps': 28, 'cfg': 6.0,
           'sampler_name': 'euler_ancestral', 'scheduler': 'normal', 'positive': ['2', 0], 'negative': ['3', 0],
           'latent_image': ['4', 0], 'denoise': 1.0}},
     '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
     '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': 'bench_sdxl'}}}

def qwen():
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_fp8_e4m3fn.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': PROMPT, 'clip': ['2', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['2', 0]}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 1328, 'height': 752, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': a.seed, 'steps': 20, 'cfg': 2.5,
           'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0],
           'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
     '10': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': 'bench_qwen'}}}

def wan(w, h, steps=20):
    half = steps // 2
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
     '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp8_e4m3fn_scaled.safetensors', 'type': 'wan'}},
     '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
     '5': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['1', 0], 'shift': 8.0}},
     '6': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['2', 0], 'shift': 8.0}},
     '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': PROMPT, 'clip': ['3', 0]}},
     '8': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['3', 0]}},
     '9': {'class_type': 'LoadImage', 'inputs': {'image': 'bench_start.png'}},
     '10': {'class_type': 'WanImageToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['4', 0],
            'width': w, 'height': h, 'length': a.frames, 'batch_size': 1, 'start_image': ['9', 0]}},
     '11': {'class_type': 'KSamplerAdvanced', 'inputs': {'model': ['5', 0], 'add_noise': 'enable', 'noise_seed': a.seed,
            'steps': steps, 'cfg': 3.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['10', 0],
            'negative': ['10', 1], 'latent_image': ['10', 2], 'start_at_step': 0, 'end_at_step': half,
            'return_with_leftover_noise': 'enable'}},
     '12': {'class_type': 'KSamplerAdvanced', 'inputs': {'model': ['6', 0], 'add_noise': 'disable', 'noise_seed': 0,
            'steps': steps, 'cfg': 3.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['10', 0],
            'negative': ['10', 1], 'latent_image': ['11', 0], 'start_at_step': half, 'end_at_step': 10000,
            'return_with_leftover_noise': 'disable'}},
     '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['4', 0]}},
     '14': {'class_type': 'CreateVideo', 'inputs': {'images': ['13', 0], 'fps': 16}},
     '15': {'class_type': 'SaveVideo', 'inputs': {'video': ['14', 0], 'filename_prefix': f'video/bench_{w}x{h}', 'format': 'auto', 'codec': 'auto'}}}

JOBS = {'sdxl': sdxl, 'qwen': qwen, 'wan480': lambda: wan(832, 480), 'wan720': lambda: wan(1280, 720)}

def sample_loop(stop, out, pid):
    proc = psutil.Process(pid) if pid else None
    while not stop.is_set():
        try:
            d = http('/system_stats')['devices'][0]
            used = d['vram_total'] - d['vram_free']; tused = d['torch_vram_total'] - d['torch_vram_free']
            out['vram_peak_gb'] = max(out.get('vram_peak_gb', 0), used / 2**30)
            out['torch_vram_peak_gb'] = max(out.get('torch_vram_peak_gb', 0), tused / 2**30)
            if proc: out['ram_peak_gb'] = max(out.get('ram_peak_gb', 0), proc.memory_info().rss / 2**30)
        except Exception:
            pass
        stop.wait(2)

def run(job):
    gpu = a.port - 8188
    pidf = rf'D:\studio_media\logs\comfy_gpu{gpu}.pid'
    pid = int(open(pidf).read().strip()) if os.path.exists(pidf) else None
    wf = JOBS[job]()
    stats, stop = {}, threading.Event()
    t = threading.Thread(target=sample_loop, args=(stop, stats, pid), daemon=True); t.start()
    t0 = time.time()
    pid_ = http('/prompt', {'prompt': wf, 'client_id': str(uuid.uuid4())})['prompt_id']
    while True:
        h = http(f'/history/{pid_}')
        if pid_ in h and h[pid_].get('status', {}).get('completed') is not None:
            st = h[pid_]['status']; break
        time.sleep(3)
    wall = time.time() - t0; stop.set(); t.join()
    msgs = {m[0]: m[1].get('timestamp') for m in st['messages'] if m[0] in ('execution_start', 'execution_success')}
    exec_s = (msgs['execution_success'] - msgs['execution_start']) / 1000 if len(msgs) == 2 else None
    r = {'tag': a.tag, 'job': job, 'port': a.port, 'seed': a.seed, 'frames': a.frames, 'status': st['status_str'],
         'wall_s': round(wall, 1), 'exec_s': exec_s, **{k: round(v, 2) for k, v in stats.items()},
         'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
    if job == 'sdxl' and st['status_str'] == 'success':
        for n in h[pid_]['outputs'].values():
            for im in n.get('images', []):
                src = rf"D:\studio_media\output\gpu{gpu}\{im['subfolder']}\{im['filename']}"
                for g in (0, 1):
                    d = rf'D:\studio_media\comfyui\input'
                    os.makedirs(d, exist_ok=True); shutil.copy(src, os.path.join(d, 'bench_start.png'))
    if st['status_str'] != 'success':
        r['error'] = json.dumps(st['messages'][-1])[:800]
    with open(RES, 'a') as f: f.write(json.dumps(r) + '\n')
    print(json.dumps(r), flush=True)

with released(comfy_ports=[a.port]):  # JAY-66: free the server's VRAM when the batch ends, also on error
    for j in a.jobs.split(','):
        run(j)
