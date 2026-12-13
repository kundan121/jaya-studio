r"""JAY-83 Q8 step 5: do LoRAs trained on the full-precision Wan 2.2 experts apply to the Q8_0 GGUF experts in our setup?
No Wan character LoRA exists yet (JAY-9 trains them after this round), so this is a mechanical check:
 1. write a synthetic rank-8 LoRA in the key layout musubi-tuner / ai-toolkit use for Wan 2.2
    (diffusion_model.blocks.N.{self_attn,cross_attn}.{q,k,v,o}.lora_A/lora_B.weight + alpha) over all 40 blocks, shapes read from the fp16
    file header, so every key must match the fp16 weight names;
 2. render a short low-res I2V clip on the Q8 low-noise expert at LoRA strength 0 and 1 (same seed) via UnetLoaderGGUF -> LoraLoaderModelOnly;
 3. pass = no 'lora key not loaded' lines in the server log for this run, and the two outputs differ.
The LoRA file is a test artefact in C:\work\studio_media_r2\models\loras (never used for content).
usage: python.exe -I q8_lora_check.py --port 8193"""
import argparse, json, os, struct, subprocess, time, glob
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8193); a = ap.parse_args()
PY = r'D:\studio_media\envs\comfy\python.exe'; HERE = os.path.dirname(os.path.abspath(__file__))
FP16 = r'D:\studio_media\models\diffusion_models\wan2.2_i2v_low_noise_14B_fp16.safetensors'
LORA = r'C:\work\studio_media_r2\models\loras\TEST_synthetic_wan22_rank8_q8check.safetensors'
with open(FP16, 'rb') as f:
    n = struct.unpack('<Q', f.read(8))[0]; hdr = json.loads(f.read(n))
import torch
from safetensors.torch import save_file
g = torch.Generator().manual_seed(1); t = {}
for k, v in hdr.items():
    if k == '__metadata__' or not k.endswith('.weight') or '_attn.' not in k or 'norm' in k: continue
    out_f, in_f = v['shape']; base = 'diffusion_model.' + k[:-len('.weight')]
    t[base + '.lora_A.weight'] = (torch.randn(8, in_f, generator=g) * 0.02).to(torch.bfloat16)
    t[base + '.lora_B.weight'] = (torch.randn(out_f, 8, generator=g) * 0.02).to(torch.bfloat16)
    t[base + '.alpha'] = torch.tensor(8.0)
os.makedirs(os.path.dirname(LORA), exist_ok=True); save_file(t, LORA)
print('lora tensors', len(t), 'modules', len(t) // 3)
LOG = rf'D:\studio_media\logs\comfy_r2_{a.port}.err.log'; log0 = os.path.getsize(LOG)
outs = {}
for s in (0.0, 1.0):
    gph = {
     '1': {'class_type': 'UnetLoaderGGUF', 'inputs': {'unet_name': 'Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf'}},
     '2': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': os.path.basename(LORA), 'strength_model': s}},
     '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp16.safetensors', 'type': 'wan', 'device': 'default'}},
     '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
     '5': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['2', 0], 'shift': 8.0}},
     '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'The cat woman waves slowly. Static camera.', 'clip': ['3', 0]}},
     '8': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'blurry, low quality', 'clip': ['3', 0]}},
     '9': {'class_type': 'LoadImage', 'inputs': {'image': 'jay62/kf_hollis_start.png'}},
     '10': {'class_type': 'WanImageToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['4', 0], 'width': 480, 'height': 272,
            'length': 17, 'batch_size': 1, 'start_image': ['9', 0]}},
     '11': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': 620299, 'steps': 4, 'cfg': 3.5, 'sampler_name': 'euler', 'scheduler': 'simple',
            'positive': ['10', 0], 'negative': ['10', 1], 'latent_image': ['10', 2], 'denoise': 1.0}},
     '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['11', 0], 'vae': ['4', 0]}},
     '99': {'class_type': 'SaveImage', 'inputs': {'images': ['13', 0], 'filename_prefix': f'jay83/q8_lora_check/s{s:.0f}'}},
    }
    p = rf'D:\studio_media\tmp\jay83_wf\q8_lora_check_s{s:.0f}.json'; json.dump(gph, open(p, 'w'), indent=1)
    subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', rf'D:\studio_media\output\r2_{a.port}',
                    '--tag', 'q8_lora_check', '--job', 'q8_lora', '--model', f'wan22_q8_lora_s{s:.0f}', '--note', 'synthetic LoRA mechanical check'])
    outs[s] = sorted(glob.glob(rf'D:\studio_media\output\r2_{a.port}\jay83\q8_lora_check\s{s:.0f}_*.png'))[-17:]
with open(LOG, 'rb') as f:
    f.seek(log0); tail = f.read().decode('utf-8', 'replace')
bad = [l for l in tail.splitlines() if 'lora key not loaded' in l.lower() or 'not loaded' in l.lower()]
from PIL import Image
d = float(np.mean([np.abs(np.asarray(Image.open(x), np.float32) - np.asarray(Image.open(y), np.float32)).mean() for x, y in zip(outs[0.0], outs[1.0])]))
res = {'lora_modules': len(t) // 3, 'keys_not_loaded_lines': len(bad), 'examples': bad[:5], 'mean_abs_pixel_diff_s0_vs_s1': round(d, 2),
       'pass': len(bad) == 0 and d > 1.0}
json.dump(res, open(r'D:\studio_media\logs\model_refresh\r2_q8_lora_check.json', 'w'), indent=1); print(res)
