"""JAY-83 video round 2: LTX-2.5 against Wan 2.2 fp16, scored at 1280x720 (round 1 found the tail-ring check unreliable at 832x480).
usage: python.exe -I video_tests_r2.py --port 8191 [--only m1,m2] [--tests v1,..] [--seeds 620201] [--dry]
Inputs (ComfyUI input dir): jay62/kf_hollis_start.png, jay62/kf_hollis_end.png, jay62/kf_both_start.png (round-1 Qwen-Edit keyframes).
LTX-2.5 settings:
 - 'distilled' = official template video_ltx2_5_i2v / _flf2v (templates 0.1.146): distilled int8-convrot, CFG 1, stage 1 at half size
   with 8 manual sigmas, x2 latent upscaler, stage 2 with 3 sigmas; FLF2V = guides at frame 0 and -1 (strength 0.7), one stage.
 - 'dev' = quality path from the LTX-2 dev template (video_ltx2_i2v): dev int8-convrot, stage 1 LTXVScheduler 20 steps CFG 4, stage 2
   dev + distilled LoRA 450 (strength 1) CFG 1 with sigmas 0.909375,0.725,0.421875,0. 'cfgsplit' = stage 1 on both cards (MultiGPU_WorkUnits).
 LTX rules: frames 8n+1 (121 = 5 s at 24 fps), width/height divisible by 32 (1280x704). The template's Gemma prompt enhancer is not used.
Wan 2.2 fp16: round-1 settings (20 steps 10/10, CFG 3.5, shift 8, TE+VAE on card 1) at 1280x720, 81 frames, 16 fps (5 s)."""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'video_tests.py'), encoding='utf-8').read().split('ap = argparse.ArgumentParser()')[0]
exec(compile(_src, 'video_tests.py', 'exec'))     # PY, NEG, TESTS (round-1 prompts), loaders, two_stage, wan_i2v (uses globals W, H, N)
W, H, N, FPS = 1280, 720, 81, 16                   # Wan comparator at 720p
LW, LH, LN, LFPS = 1280, 704, 121, 24              # LTX-2.5
WF_DIR = r'D:\studio_media\tmp\jay83_wf'
DIST = 'ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors'
DEV = 'ltx-2.5-22b-dev-transformer-comfy-int8-convrot.safetensors'
TE = 'gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors'
LNEG = ('blurry, out of focus, overexposed, low contrast, washed out colours, noise, flicker, morphing, deformed, extra limbs, text, '
        'subtitles, watermark, 3D render, photo, live action, speech, talking, music')
SIL = ' No dialogue; quiet room tone only.'
PROMPTS = {
 'v1_i2v_hollis': TESTS['v1_i2v_hollis'].replace('LEhollis', 'The cat woman') + SIL,
 'v2_flf2v_hollis': TESTS['v2_flf2v_hollis'].replace('LEhollis', 'The cat woman') + SIL,
 'v3_two_chars': ('Static wide shot in a small apartment hallway. The cat woman on the left holds up a rent notice and taps it; the raccoon man '
                  'on the right shrugs with an innocent smile and slowly backs away. Both keep their exact designs, colours and outfits. '
                  'Painterly 2D feature-animation style, soft lighting.' + SIL),
}
WAN_PROMPTS = {'v1_i2v_hollis': TESTS['v1_i2v_hollis'], 'v2_flf2v_hollis': TESTS['v2_flf2v_hollis'],
               'v3_two_chars': PROMPTS['v3_two_chars'].replace(SIL, '')}

def ltx_common(g, prompt, model_name):
    g['1'] = {'class_type': 'UNETLoader', 'inputs': {'unet_name': model_name, 'weight_dtype': 'default'}}
    g['2'] = {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TE, 'type': 'ltxv', 'device': 'default'}}
    g['3'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ltx-2.5-video-vae-bf16.safetensors'}}
    g['4'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ltx-2.5-audio-vae-bf16.safetensors'}}
    g['5'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}}
    g['6'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': LNEG, 'clip': ['2', 0]}}
    g['7'] = {'class_type': 'LTXVConditioning', 'inputs': {'positive': ['5', 0], 'negative': ['6', 0], 'frame_rate': float(LFPS)}}
    g['8'] = {'class_type': 'LTXVEmptyLatentAudio', 'inputs': {'frames_number': LN, 'frame_rate': LFPS, 'batch_size': 1, 'audio_vae': ['4', 0]}}
    return g

def load_img(g, nid, name, w, h):
    g[nid] = {'class_type': 'LoadImage', 'inputs': {'image': name}}
    g[nid + 's'] = {'class_type': 'ImageScale', 'inputs': {'image': [nid, 0], 'upscale_method': 'lanczos', 'width': w, 'height': h, 'crop': 'center'}}
    g[nid + 'p'] = {'class_type': 'LTXVPreprocess', 'inputs': {'image': [nid + 's', 0], 'img_compression': 18}}
    return [nid + 'p', 0]

def finish(g, av_node, crop=None):
    g['40'] = {'class_type': 'LTXVSeparateAVLatent', 'inputs': {'av_latent': [av_node, 0]}}
    vid = ['40', 0]
    if crop:
        g['41'] = {'class_type': 'LTXVCropGuides', 'inputs': {'positive': crop[0], 'negative': crop[1], 'latent': ['40', 0]}}
        vid = ['41', 2]
    g['13'] = {'class_type': 'VAEDecodeTiled', 'inputs': {'samples': vid, 'vae': ['3', 0], 'tile_size': 512, 'overlap': 64, 'temporal_size': 64, 'temporal_overlap': 16}}
    g['14'] = {'class_type': 'LTXVAudioVAEDecode', 'inputs': {'samples': ['40', 1], 'audio_vae': ['4', 0]}}
    return g

def ltx_i2v(prompt, seed, start, mode='distilled', cfgsplit=1):
    """Two stages: half size, x2 latent upscale, refine. mode distilled | dev."""
    g = ltx_common({}, prompt, DIST if mode == 'distilled' else DEV)
    img_half = load_img(g, '20', start, LW // 2, LH // 2); img_full = load_img(g, '21', start, LW, LH)
    g['9'] = {'class_type': 'EmptyLTXVLatentVideo', 'inputs': {'width': LW // 2, 'height': LH // 2, 'length': LN, 'batch_size': 1}}
    g['10'] = {'class_type': 'LTXVImgToVideoInplace', 'inputs': {'vae': ['3', 0], 'image': img_half, 'latent': ['9', 0], 'strength': 1.0 if mode == 'dev' else 0.7, 'bypass': False}}
    g['11'] = {'class_type': 'LTXVConcatAVLatent', 'inputs': {'video_latent': ['10', 0], 'audio_latent': ['8', 0]}}
    m1 = ['1', 0]
    if mode == 'dev':
        if cfgsplit > 1:
            g['25'] = {'class_type': 'MultiGPU_WorkUnits', 'inputs': {'model': ['1', 0], 'max_gpus': cfgsplit}}; m1 = ['25', 0]
        g['30'] = {'class_type': 'CFGGuider', 'inputs': {'model': m1, 'positive': ['7', 0], 'negative': ['7', 1], 'cfg': 4.0}}
        g['31'] = {'class_type': 'LTXVScheduler', 'inputs': {'steps': 20, 'max_shift': 2.05, 'base_shift': 0.95, 'stretch': True, 'terminal': 0.1, 'latent': ['11', 0]}}
        g['32'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}}
    else:
        g['30'] = {'class_type': 'LTXVDualCFGGuider', 'inputs': {'model': m1, 'positive': ['7', 0], 'negative': ['7', 1], 'video_cfg': 1.0, 'audio_cfg': 1.0}}
        g['31'] = {'class_type': 'ManualSigmas', 'inputs': {'sigmas': '1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0'}}
        g['32'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler_ancestral'}}
    g['33'] = {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed}}
    g['34'] = {'class_type': 'SamplerCustomAdvanced', 'inputs': {'noise': ['33', 0], 'guider': ['30', 0], 'sampler': ['32', 0], 'sigmas': ['31', 0], 'latent_image': ['11', 0]}}
    g['35'] = {'class_type': 'LTXVSeparateAVLatent', 'inputs': {'av_latent': ['34', 0]}}
    g['36'] = {'class_type': 'LatentUpscaleModelLoader', 'inputs': {'model_name': 'ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors'}}
    g['37'] = {'class_type': 'LTXVLatentUpsampler', 'inputs': {'samples': ['35', 0], 'upscale_model': ['36', 0], 'vae': ['3', 0]}}
    g['38'] = {'class_type': 'LTXVImgToVideoInplace', 'inputs': {'vae': ['3', 0], 'image': img_full, 'latent': ['37', 0], 'strength': 1.0, 'bypass': False}}
    g['39'] = {'class_type': 'LTXVConcatAVLatent', 'inputs': {'video_latent': ['38', 0], 'audio_latent': ['35', 1]}}
    m2 = ['1', 0]
    if mode == 'dev':
        g['26'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'ltx-2.5-22b-distilled-lora-450-bf16.safetensors', 'strength_model': 1.0}}
        m2 = ['26', 0]
        sig2, smp2 = '0.909375, 0.725, 0.421875, 0.0', 'gradient_estimation'
    else:
        sig2, smp2 = '0.85, 0.7250, 0.4219, 0.0', 'euler_ancestral'
    g['42'] = {'class_type': 'LTXVDualCFGGuider', 'inputs': {'model': m2, 'positive': ['7', 0], 'negative': ['7', 1], 'video_cfg': 1.0, 'audio_cfg': 1.0}}
    g['43'] = {'class_type': 'ManualSigmas', 'inputs': {'sigmas': sig2}}
    g['44'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': smp2}}
    g['45'] = {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed + 1}}
    g['46'] = {'class_type': 'SamplerCustomAdvanced', 'inputs': {'noise': ['45', 0], 'guider': ['42', 0], 'sampler': ['44', 0], 'sigmas': ['43', 0], 'latent_image': ['39', 0]}}
    return finish(g, '46')

def ltx_flf2v(prompt, seed, start, end, mode='distilled'):
    """One stage at full size, guides at the first and last frame (official FLF2V template)."""
    g = ltx_common({}, prompt, DIST if mode == 'distilled' else DEV)
    a_img = load_img(g, '20', start, LW, LH); b_img = load_img(g, '21', end, LW, LH)
    g['9'] = {'class_type': 'EmptyLTXVLatentVideo', 'inputs': {'width': LW, 'height': LH, 'length': LN, 'batch_size': 1}}
    g['15'] = {'class_type': 'LTXVAddGuide', 'inputs': {'positive': ['7', 0], 'negative': ['7', 1], 'vae': ['3', 0], 'latent': ['9', 0], 'image': a_img, 'frame_idx': 0, 'strength': 0.7}}
    g['16'] = {'class_type': 'LTXVAddGuide', 'inputs': {'positive': ['15', 0], 'negative': ['15', 1], 'vae': ['3', 0], 'latent': ['15', 2], 'image': b_img, 'frame_idx': -1, 'strength': 0.7}}
    g['11'] = {'class_type': 'LTXVConcatAVLatent', 'inputs': {'video_latent': ['16', 2], 'audio_latent': ['8', 0]}}
    if mode == 'dev':
        g['30'] = {'class_type': 'CFGGuider', 'inputs': {'model': ['1', 0], 'positive': ['16', 0], 'negative': ['16', 1], 'cfg': 4.0}}
        g['31'] = {'class_type': 'LTXVScheduler', 'inputs': {'steps': 30, 'max_shift': 2.05, 'base_shift': 0.95, 'stretch': True, 'terminal': 0.1, 'latent': ['11', 0]}}
        g['32'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}}
    else:
        g['30'] = {'class_type': 'LTXVDualCFGGuider', 'inputs': {'model': ['1', 0], 'positive': ['16', 0], 'negative': ['16', 1], 'video_cfg': 1.0, 'audio_cfg': 1.0}}
        g['31'] = {'class_type': 'ManualSigmas', 'inputs': {'sigmas': '1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0'}}
        g['32'] = {'class_type': 'SamplerEulerAncestral', 'inputs': {'eta': 0.0, 's_noise': 1.0}}
    g['33'] = {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed}}
    g['34'] = {'class_type': 'SamplerCustomAdvanced', 'inputs': {'noise': ['33', 0], 'guider': ['30', 0], 'sampler': ['32', 0], 'sigmas': ['31', 0], 'latent_image': ['11', 0]}}
    return finish(g, '34', crop=(['16', 0], ['16', 1]))

def wan_q8(prompt, seed, start, end=None, cfgsplit=1):
    """Wan 2.2 I2V/FLF2V with the Q8_0 GGUF experts (QuantStack, owner decision 'Keep Q8', JAY-2 8 Dec 2026), loaded with
    ComfyUI-GGUF UnetLoaderGGUF; umt5 fp16 text encoder and VAE on card 1 as in the line-up. Same steps/cfg/shift as fp16."""
    g = wan_i2v(prompt, seed, start, 'fp16', 'gpu:1', 'gpu:1', cfgsplit=cfgsplit, end=end)
    g['1'] = {'class_type': 'UnetLoaderGGUF', 'inputs': {'unet_name': 'Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf'}}
    g['2'] = {'class_type': 'UnetLoaderGGUF', 'inputs': {'unet_name': 'Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf'}}
    return g

KF = {'start': 'jay62/kf_hollis_start.png', 'end': 'jay62/kf_hollis_end.png', 'both': 'jay62/kf_both_start.png'}
MODELS = {
 'v1_i2v_hollis': {
   'ltx25_distilled': lambda p, s: ltx_i2v(p, s, KF['start']),
   'ltx25_dev': lambda p, s: ltx_i2v(p, s, KF['start'], 'dev'),
   'ltx25_dev_cfgsplit': lambda p, s: ltx_i2v(p, s, KF['start'], 'dev', cfgsplit=2),
   'wan22_fp16_split_720p': lambda p, s: wan_i2v(p, s, KF['start'], 'fp16', 'gpu:1', 'gpu:1'),
   'wan22_q8_720p': lambda p, s: wan_q8(p, s, KF['start']),
   'wan22_q8_cfgsplit_720p': lambda p, s: wan_q8(p, s, KF['start'], cfgsplit=2),
   # same graphs, run on a server started WITH sage attention (start_r2.ps1 without -NoSage)
   'wan22_q8_sage_720p': lambda p, s: wan_q8(p, s, KF['start']),
   'wan22_q8_cfgsplit_sage_720p': lambda p, s: wan_q8(p, s, KF['start'], cfgsplit=2),
   # GGUF models cannot be cloned by MultiGPU_WorkUnits (ComfyUI error: loader lacks cached_patcher_init), so the CFG-split speed
   # route is tested with the fp8_scaled experts (core UNETLoader, ~14 GB each, fit one card), sage server
   'wan22_fp8_cfgsplit_sage_720p': lambda p, s: wan_i2v(p, s, KF['start'], 'fp8', 'gpu:1', 'gpu:1', cfgsplit=2)},
 'v2_flf2v_hollis': {
   'ltx25_distilled': lambda p, s: ltx_flf2v(p, s, KF['start'], KF['end']),
   'ltx25_dev': lambda p, s: ltx_flf2v(p, s, KF['start'], KF['end'], 'dev'),
   'wan22_fp16_split_720p': lambda p, s: wan_i2v(p, s, KF['start'], 'fp16', 'gpu:1', 'gpu:1', end=KF['end']),
   'wan22_q8_720p': lambda p, s: wan_q8(p, s, KF['start'], end=KF['end'])},
 'v3_two_chars': {
   'ltx25_distilled': lambda p, s: ltx_i2v(p, s, KF['both']),
   'ltx25_dev': lambda p, s: ltx_i2v(p, s, KF['both'], 'dev'),
   'wan22_fp16_split_720p': lambda p, s: wan_i2v(p, s, KF['both'], 'fp16', 'gpu:1', 'gpu:1'),
   'wan22_q8_720p': lambda p, s: wan_q8(p, s, KF['both'])},
}
ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8191); ap.add_argument('--only', default=''); ap.add_argument('--tests', default='')
ap.add_argument('--seeds', default='620201'); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
only = set(filter(None, a.only.split(','))); tests = set(filter(None, a.tests.split(',')))
for tid, models in MODELS.items():
    if tests and tid not in tests: continue
    for mid, build in models.items():
        if only and mid not in only: continue
        is_wan = mid.startswith('wan')
        for seed in map(int, a.seeds.split(',')):
            g = build((WAN_PROMPTS if is_wan else PROMPTS)[tid], seed)
            fps = FPS if is_wan else LFPS
            vid = {'images': ['13', 0], 'fps': float(fps)}
            if not is_wan: vid['audio'] = ['14', 0]
            g['98'] = {'class_type': 'CreateVideo', 'inputs': vid}
            g['99'] = {'class_type': 'SaveVideo', 'inputs': {'video': ['98', 0], 'filename_prefix': f'jay83/{tid}/{mid}_s{seed}', 'format': 'auto', 'codec': 'auto'}}
            p = os.path.join(WF_DIR, f'{tid}__{mid}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            print('RUN', tid, mid, seed, flush=True)
            if not a.dry:
                subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', rf'D:\studio_media\output\r2_{a.port}', '--tag', 'video_r2', '--job', tid,
                                '--model', mid, '--note', f'seed={seed}'])
