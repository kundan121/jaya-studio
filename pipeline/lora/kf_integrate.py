r"""JAY-168 decision 3, fix option (iii) (11 Dec 2026): a final whole-frame low-denoise pass WITHOUT the character LoRAs, to
blend a light rim ("halo") around Mosh into the hallway. Qwen-Image-Edit-2511 fp8mixed, text encoder on CPU, the keyframe
is both image 1 and the start latent; denoise 0.20-0.30; 40 scheduled steps, CFG 4.0, shift 3.1, CFGNorm, euler/simple.
usage: D:\studio_media\envs\comfy\python.exe -I kf_integrate.py --port 8196 --image jay9/halo/kf_s700403.png --tag s700403
       [--denoise 0.25] [--seed 710001] [--dry]
Output: D:\studio_media\output\jay9_ckpt\kf_int\<tag>_d<denoise>_00001_.png ; take logged by take.py (tag jay9_kf)."""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves the script folder off sys.path
from ckpt_test import PY, TAKE, WF_DIR, negative

TEXT = ('Keep this image exactly as it is: the same two characters, the same poses, faces, outfits, colours, hallway, lighting '
        'and camera framing. Only blend the outlines of the characters naturally into the hallway lighting, with no light '
        'outline, rim or halo around either character. Painterly 2D feature-animation style.')


def graph(image, tag, denoise, seed):
    neg = negative('hollis') + ', ' + negative('mosh')
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_fp8mixed.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image', 'device': 'cpu'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
        '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
        '20': {'class_type': 'LoadImage', 'inputs': {'image': image}},
        '21': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['20', 0], 'vae': ['3', 0]}},
        '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': TEXT, 'image1': ['20', 0]}},
        '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': neg, 'image1': ['20', 0]}},
        '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['21', 0], 'denoise': denoise}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
        '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'kf_int/{tag}_d{denoise:g}'}}}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8196); ap.add_argument('--image', required=True)
    ap.add_argument('--tag', required=True); ap.add_argument('--denoise', type=float, default=0.25)
    ap.add_argument('--seed', type=int, default=710001); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    p = os.path.join(WF_DIR, f'kf_int__{a.tag}_d{a.denoise:g}.json')
    json.dump(graph(a.image, a.tag, a.denoise, a.seed), open(p, 'w', encoding='utf-8'), indent=1)
    print('RUN kf_int', a.tag, a.denoise, flush=True)
    if not a.dry:
        subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--outdir', r'D:\studio_media\output\jay9_ckpt', '--tag', 'jay9_kf',
                        '--job', 'kf_int', '--model', 'edit2511_fp8mixed (no LoRA) integrate pass', '--keep',
                        '--note', f'JAY-168 halo fix (iii); image={a.image}; denoise={a.denoise}; seed={a.seed}; {TEXT}'])
