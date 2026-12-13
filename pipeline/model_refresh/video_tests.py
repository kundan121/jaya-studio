"""JAY-62 video quality test: fixed seeds, keyframes made from the approved Hollis/Mosh sheets, same prompt per test.
usage: python.exe -I video_tests.py --start <img in comfy input> [--end <img>] [--only m1,m2] [--tests v1,..] [--seeds 620201,620202]
       [--port 8190] [--dry]
Settings follow the official ComfyUI templates (video_wan2_2_14B_flf2v / _i2v, video_bernini_r_*, video_wan_animate2),
without the speed LoRAs (quality first): Wan 2.2 20 steps split 10/10, cfg 3.5, shift 8; Bernini-R 40 steps split 20, cfg 5,
res_multistep; Animate-2 20 steps, cfg 1, shift 5, pose cache in RAM. 832x480, 81 frames, 16 fps (Animate-2: 16 fps too)."""
import argparse, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay62_wf'
W, H, N, FPS = 832, 480, 81, 16
NEG = ('bright saturated colours, overexposed, static, blurry details, subtitles, text, watermark, worst quality, low quality, '
       'jpeg artifacts, ugly, extra fingers, poorly drawn hands, poorly drawn face, deformed, disfigured, extra limbs, fused fingers, '
       'still picture, cluttered background, three legs, walking backwards, 3D render, photo, morphing, flicker, neon')
TESTS = {
 'v1_i2v_hollis': 'LEhollis tears open the envelope, reads the letter, and her ears flatten in annoyance. Static camera, painterly 2D feature-animation style.',
 'v2_flf2v_hollis': 'LEhollis tears the envelope open, pulls out the letter and reads it with both hands, eyes widening in disbelief. Static camera, painterly 2D feature-animation style.',
 'v3_r2v_both': ('Two characters in a small apartment hallway, static wide shot: the cat woman from reference 1 holds up a rent notice and taps it, '
                 'the raccoon man from reference 2 shrugs with an innocent smile and slowly backs away. Keep both designs, colours and outfits '
                 'exactly as in the references. Painterly 2D feature-animation style, soft lighting.'),
 'v4_animate_mosh': 'LEmosh performs the same motion as the pose video. Static camera, painterly 2D feature-animation style.',
}

def loaders(prec, te_dev='default', vae_dev='default'):
    hi, lo = {'fp8': ('wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors', 'wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors'),
              'fp16': ('wan2.2_i2v_high_noise_14B_fp16.safetensors', 'wan2.2_i2v_low_noise_14B_fp16.safetensors')}[prec]
    te = 'umt5_xxl_fp8_e4m3fn_scaled.safetensors' if prec == 'fp8' else 'umt5_xxl_fp16.safetensors'
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': hi, 'weight_dtype': 'default'}},
     '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': lo, 'weight_dtype': 'default'}},
     '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': te, 'type': 'wan', 'device': 'default'}},
     '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
     '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['3', 0], 'device': te_dev}},
     '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['4', 0], 'device': vae_dev}},
     '5': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['1', 0], 'shift': 8.0}},
     '6': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['2', 0], 'shift': 8.0}},
    }

def two_stage(g, cond_node, seed, steps=20, cfg=3.5, cfgsplit=1):
    m_hi, m_lo = ['5', 0], ['6', 0]
    if cfgsplit > 1:
        g['25'] = {'class_type': 'MultiGPU_WorkUnits', 'inputs': {'model': ['5', 0], 'max_gpus': cfgsplit}}
        g['26'] = {'class_type': 'MultiGPU_WorkUnits', 'inputs': {'model': ['6', 0], 'max_gpus': cfgsplit}}
        m_hi, m_lo = ['25', 0], ['26', 0]
    half = steps // 2
    g['11'] = {'class_type': 'KSamplerAdvanced', 'inputs': {'model': m_hi, 'add_noise': 'enable', 'noise_seed': seed, 'steps': steps,
               'cfg': cfg, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': [cond_node, 0], 'negative': [cond_node, 1],
               'latent_image': [cond_node, 2], 'start_at_step': 0, 'end_at_step': half, 'return_with_leftover_noise': 'enable'}}
    g['12'] = {'class_type': 'KSamplerAdvanced', 'inputs': {'model': m_lo, 'add_noise': 'disable', 'noise_seed': 0, 'steps': steps,
               'cfg': cfg, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': [cond_node, 0], 'negative': [cond_node, 1],
               'latent_image': ['11', 0], 'start_at_step': half, 'end_at_step': 10000, 'return_with_leftover_noise': 'disable'}}
    g['13'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['22', 0]}}
    return g

def wan_i2v(prompt, seed, start, prec, te_dev='default', vae_dev='default', cfgsplit=1, end=None):
    g = loaders(prec, te_dev, vae_dev)
    g['7'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['21', 0]}}
    g['8'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['21', 0]}}
    g['9'] = {'class_type': 'LoadImage', 'inputs': {'image': start}}
    if end:
        g['19'] = {'class_type': 'LoadImage', 'inputs': {'image': end}}
        g['10'] = {'class_type': 'WanFirstLastFrameToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['22', 0],
                   'width': W, 'height': H, 'length': N, 'batch_size': 1, 'start_image': ['9', 0], 'end_image': ['19', 0]}}
    else:
        g['10'] = {'class_type': 'WanImageToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['22', 0],
                   'width': W, 'height': H, 'length': N, 'batch_size': 1, 'start_image': ['9', 0]}}
    return two_stage(g, '10', seed, cfgsplit=cfgsplit)

def bernini(prompt, seed, refs):
    g = {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_bernini_r_high_noise_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_bernini_r_low_noise_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
     '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp8_e4m3fn_scaled.safetensors', 'type': 'wan', 'device': 'default'}},
     '22': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
     '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'You are a helpful assistant.\n' + prompt, 'clip': ['3', 0]}},
     '8': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['3', 0]}},
     '10': {'class_type': 'BerniniConditioning', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['22', 0], 'width': W,
            'height': H, 'length': N, 'batch_size': 1, 'ref_max_size': 848}},
     '14': {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'res_multistep'}},
     '15': {'class_type': 'BasicScheduler', 'inputs': {'model': ['1', 0], 'scheduler': 'simple', 'steps': 40, 'denoise': 1.0}},
     '16': {'class_type': 'SplitSigmas', 'inputs': {'sigmas': ['15', 0], 'step': 20}},
     '11': {'class_type': 'SamplerCustom', 'inputs': {'model': ['1', 0], 'add_noise': True, 'noise_seed': seed, 'cfg': 5.0,
            'positive': ['10', 0], 'negative': ['10', 1], 'sampler': ['14', 0], 'sigmas': ['16', 0], 'latent_image': ['10', 2]}},
     '12': {'class_type': 'SamplerCustom', 'inputs': {'model': ['2', 0], 'add_noise': False, 'noise_seed': 0, 'cfg': 5.0,
            'positive': ['10', 0], 'negative': ['10', 1], 'sampler': ['14', 0], 'sigmas': ['16', 1], 'latent_image': ['11', 0]}},
     '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['22', 0]}},
    }
    for i, r in enumerate(refs, 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        g['10']['inputs'][f'reference_images.reference_image_{i - 1}'] = [f'30{i}', 0]
    return g

def animate2(prompt, seed, ref, pose_video):
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan_animate_2_bf16.safetensors', 'weight_dtype': 'default'}},
     '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp16.safetensors', 'type': 'wan', 'device': 'default'}},
     '22': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
     '23': {'class_type': 'CLIPVisionLoader', 'inputs': {'clip_name': 'clip_vision_h.safetensors'}},
     '5': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['1', 0], 'shift': 5.0}},
     '6': {'class_type': 'WanAnimate2Cache', 'inputs': {'model': ['5', 0], 'device': 'cpu', 'dtype': 'default'}},
     '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['3', 0]}},
     '8': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['3', 0]}},
     '9': {'class_type': 'LoadImage', 'inputs': {'image': ref}},
     '17': {'class_type': 'LoadVideo', 'inputs': {'file': pose_video}},
     '18': {'class_type': 'GetVideoComponents', 'inputs': {'video': ['17', 0]}},
     '24': {'class_type': 'CLIPVisionEncode', 'inputs': {'clip_vision': ['23', 0], 'image': ['9', 0], 'crop': 'none'}},
     '10': {'class_type': 'WanAnimate2ToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['22', 0], 'width': W,
            'height': H, 'length': N, 'batch_size': 1, 'video_frame_offset': 0, 'pose_strength': 1.0, 'pose_start_percent': 0.0,
            'pose_end_percent': 1.0, 'reference_image_strength': 1.0, 'reference_image': ['9', 0], 'pose_video': ['18', 0],
            'clip_vision_output': ['24', 0]}},
     '14': {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}},
     '15': {'class_type': 'BasicScheduler', 'inputs': {'model': ['5', 0], 'scheduler': 'simple', 'steps': 20, 'denoise': 1.0}},
     '11': {'class_type': 'SamplerCustom', 'inputs': {'model': ['6', 0], 'add_noise': True, 'noise_seed': seed, 'cfg': 1.0,
            'positive': ['10', 0], 'negative': ['10', 1], 'sampler': ['14', 0], 'sigmas': ['15', 0], 'latent_image': ['10', 2]}},
     '16': {'class_type': 'TrimVideoLatent', 'inputs': {'samples': ['11', 0], 'trim_amount': ['10', 3]}},
     '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['16', 0], 'vae': ['22', 0]}},
    }

ap = argparse.ArgumentParser()
ap.add_argument('--start', default=''); ap.add_argument('--end', default=''); ap.add_argument('--pose', default='')
ap.add_argument('--port', type=int, default=8190); ap.add_argument('--only', default=''); ap.add_argument('--tests', default='')
ap.add_argument('--seeds', default='620201,620202'); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
MODELS = {
 'v1_i2v_hollis': {'wan22_fp8': lambda p, s: wan_i2v(p, s, a.start, 'fp8'),
                   'wan22_fp8_cfgsplit': lambda p, s: wan_i2v(p, s, a.start, 'fp8', 'gpu:1', 'gpu:1', cfgsplit=2),
                   'wan22_fp16_split': lambda p, s: wan_i2v(p, s, a.start, 'fp16', 'gpu:1', 'gpu:1')},
 'v2_flf2v_hollis': {'wan22_fp8': lambda p, s: wan_i2v(p, s, a.start, 'fp8', end=a.end),
                     'wan22_fp16_split': lambda p, s: wan_i2v(p, s, a.start, 'fp16', 'gpu:1', 'gpu:1', end=a.end)},
 'v3_r2v_both': {'bernini_r_fp8': lambda p, s: bernini(p, s, ['jay62/hollis_turn_front.png', 'jay62/mosh_turn_front.png']),
                 'wan22_fp8_i2v_from_keyframe': lambda p, s: wan_i2v(p, s, a.start, 'fp8')},
 'v4_animate_mosh': {'animate2_bf16': lambda p, s: animate2(p, s, 'jay62/mosh_turn_front.png', a.pose),
                     # same, reference letterboxed to 832x480 (the portrait sheet was centre-cropped and lost the head)
                     'animate2_bf16_padref': lambda p, s: animate2(p, s, 'jay62/mosh_turn_front_pad832.png', a.pose)},
}
os.makedirs(WF_DIR, exist_ok=True)
only = set(filter(None, a.only.split(','))); tests = set(filter(None, a.tests.split(',')))
for tid, prompt in TESTS.items():
    if tests and tid not in tests: continue
    for mid, build in MODELS[tid].items():
        if only and mid not in only: continue
        for seed in map(int, a.seeds.split(',')):
            g = build(prompt, seed)
            g['98'] = {'class_type': 'CreateVideo', 'inputs': {'images': ['13', 0], 'fps': FPS}}
            g['99'] = {'class_type': 'SaveVideo', 'inputs': {'video': ['98', 0], 'filename_prefix': f'jay62/{tid}/{mid}_s{seed}', 'format': 'auto', 'codec': 'auto'}}
            p = os.path.join(WF_DIR, f'{tid}__{mid}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            print('RUN', tid, mid, seed, flush=True)
            if not a.dry:
                subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--tag', 'video_r1', '--job', tid,
                                '--model', mid, '--note', f'start={a.start} end={a.end} pose={a.pose} seed={seed}'])
