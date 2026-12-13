"""JAY-83 upscale round 2 (job A3): SeedVR2 7B / 7B-sharp and RelayVSR x4 (native), LTX-2.5 Refine-Details (ComfyUI-LTXVideo, separate
builder added once the nodes load). Source: round-1 Wan 2.2 fp16 I2V take (832x480, 81 frames, 16 fps), staged as
input/jay83/src_wan_fp16_v1_832x480.mp4. Targets: x2 = 1664x960, x4 = 3328x1920 (both divisible by 32; 81 = 8n+1 frames).
Settings follow the official templates utility_seedvr2_*_upscale_video and utility_relayvsr_video_x4_upscale (templates 0.1.146):
SeedVR2 1 step, CFG 1, euler/simple, colour correction none, temporal chunking auto (needed on 24 GB at x4); RelayVSR 1 step, CFG 1, detail 1.
usage: python.exe -I upscale_tests_r2.py --port 8191 [--only m1,m2] [--dry]"""
import argparse, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay83_wf'
SRC = 'jay83/src_wan_fp16_v1_832x480.mp4'
SEED = 620301

def src(g):
    g['1'] = {'class_type': 'LoadVideo', 'inputs': {'file': SRC}}
    g['2'] = {'class_type': 'GetVideoComponents', 'inputs': {'video': ['1', 0]}}
    return g

def seedvr2(unet, mult, chunk=True):
    g = src({})
    g['3'] = {'class_type': 'UNETLoader', 'inputs': {'unet_name': unet, 'weight_dtype': 'default'}}
    g['4'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': 'seedvr2_ema_vae_fp16.safetensors'}}
    g['5'] = {'class_type': 'ResizeImageMaskNode', 'inputs': {'input': ['2', 0], 'resize_type': 'scale by multiplier', 'resize_type.multiplier': float(mult), 'scale_method': 'lanczos'}}
    g['6'] = {'class_type': 'SeedVR2Preprocess', 'inputs': {'resized_images': ['5', 0]}}
    g['7'] = {'class_type': 'VAEEncodeTiled', 'inputs': {'pixels': ['6', 0], 'vae': ['4', 0], 'tile_size': 512, 'overlap': 128, 'temporal_size': 64, 'temporal_overlap': 8}}
    lat = ['7', 0]
    if chunk:
        g['8'] = {'class_type': 'SeedVR2TemporalChunk', 'inputs': {'latent': ['7', 0], 'temporal_overlap': 0, 'chunking_mode': 'auto'}}
        lat = ['8', 0]
    g['9'] = {'class_type': 'SeedVR2Conditioning', 'inputs': {'model': ['3', 0], 'vae_conditioning': lat}}
    g['10'] = {'class_type': 'KSampler', 'inputs': {'model': ['3', 0], 'seed': SEED, 'steps': 1, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple',
               'positive': ['9', 0], 'negative': ['9', 1], 'latent_image': lat, 'denoise': 1.0}}
    out = ['10', 0]
    if chunk:
        g['11'] = {'class_type': 'SeedVR2TemporalMerge', 'inputs': {'latents': ['10', 0], 'temporal_overlap': ['8', 1]}}
        out = ['11', 0]
    g['12'] = {'class_type': 'VAEDecodeTiled', 'inputs': {'samples': out, 'vae': ['4', 0], 'tile_size': 512, 'overlap': 128, 'temporal_size': 64, 'temporal_overlap': 8}}
    g['13'] = {'class_type': 'SeedVR2PostProcessing', 'inputs': {'images': ['12', 0], 'original_resized_images': ['5', 0], 'color_correction_method': 'none'}}
    return g, ['13', 0]

def relayvsr():
    g = src({})
    g['3'] = {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'relayvsr_x4_int8_convrot.safetensors', 'weight_dtype': 'default'}}
    g['4'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': 'relayvsr_flash_vae_x4_fp32.safetensors'}}
    g['5'] = {'class_type': 'RelayVSRConditioning', 'inputs': {'model': ['3', 0], 'images': ['2', 0]}}
    g['6'] = {'class_type': 'KSampler', 'inputs': {'model': ['3', 0], 'seed': SEED, 'steps': 1, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple',
              'positive': ['5', 0], 'negative': ['5', 0], 'latent_image': ['5', 1], 'denoise': 1.0}}
    g['7'] = {'class_type': 'VSRDecode', 'inputs': {'vae': ['4', 0], 'samples': ['6', 0], 'images': ['2', 0], 'detail': 1.0}}
    return g, ['7', 0]

REFINE_PROMPT = ('Clean 2D feature-animation look, crisp even line art, flat cel shading with soft gradients, stable colours, '
                 'warm indoor lighting, sharp and clean, no film grain.')
REFINE_NEG = 'blurry, noise, film grain, jpeg artifacts, flicker, extra texture, photo, 3D render, distorted, watermark, text'

def ltx_refine(output_size, tile_size='HD'):
    """LTX-2.5 distilled + IC-LoRA Refine-Details, single-stage tiled fusion, wired as the ComfyUI-LTXVideo example
    LTX-2.5_V2V_TiledFusion_Upscale (subgraphs flattened; audio path and the Gemma prompt enhancer / GemmaAPITextEncode left out:
    our source has no audio and the API encoder is an online service). 8 distilled steps, euler, CFG 1, overlap 0.5."""
    g = src({})
    g['3'] = {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors', 'weight_dtype': 'default'}}
    g['4'] = {'class_type': 'LTXICLoRALoaderModelOnly', 'inputs': {'model': ['3', 0], 'lora_name': 'ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors', 'strength_model': 1.0}}
    g['5'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ltx-2.5-video-vae-bf16.safetensors'}}
    g['6'] = {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors', 'type': 'ltxv', 'device': 'default'}}
    g['7'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': REFINE_PROMPT, 'clip': ['6', 0]}}
    g['8'] = {'class_type': 'CLIPTextEncode', 'inputs': {'text': REFINE_NEG, 'clip': ['6', 0]}}
    g['9'] = {'class_type': 'LTXVConditioning', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'frame_rate': ['2', 2]}}
    g['10'] = {'class_type': 'LTXVGetTilingSizes', 'inputs': {'image': ['2', 0], 'width': 832, 'height': 480, 'frame_count': 81,
               'tile_size': tile_size, 'initial_canvas_size': 'FullHD', 'output_size': output_size}}
    g['11'] = {'class_type': 'EmptyLTXVLatentVideo', 'inputs': {'width': ['10', 4], 'height': ['10', 5], 'length': 81, 'batch_size': 1}}
    g['12'] = {'class_type': 'ImageScale', 'inputs': {'image': ['2', 0], 'upscale_method': 'lanczos', 'width': ['10', 4], 'height': ['10', 5], 'crop': 'disabled'}}
    g['13'] = {'class_type': 'LTXAddVideoICLoRAGuide', 'inputs': {'positive': ['9', 0], 'negative': ['9', 1], 'vae': ['5', 0], 'latent': ['11', 0], 'image': ['12', 0],
               'frame_idx': 0, 'strength': 1.0, 'latent_downscale_factor': ['4', 1], 'crop': 'disabled', 'use_tiled_encode': False,
               'tile_size': 256, 'tile_overlap': 64, 'use_streaming': True, 'tile_frames': ['10', 7]}}
    g['14'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}}
    g['15'] = {'class_type': 'ManualSigmas', 'inputs': {'sigmas': '1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0'}}
    g['16'] = {'class_type': 'LTXVTiledFusionSampler', 'inputs': {'model': ['4', 0], 'positive': ['13', 0], 'negative': ['13', 1], 'latents': ['13', 2],
               'sigmas': ['15', 0], 'sampler': ['14', 0], 'seed': SEED, 'cfg': 1.0, 'tile_width': ['10', 2], 'tile_height': ['10', 3],
               'overlap_frac': ['10', 6], 'blend_var': 0.05, 'grid_cycle': 1, 'tile_frames': ['10', 7], 'vae': ['5', 0], 'canvas_device': 'auto'}}
    g['17'] = {'class_type': 'VAEDecodeTiled', 'inputs': {'samples': ['16', 0], 'vae': ['5', 0], 'tile_size': 512, 'overlap': 64, 'temporal_size': 128, 'temporal_overlap': 32}}
    return g, ['17', 0]

MODELS = {
 'ltx25_refine_fullhd': lambda: ltx_refine('FullHD'),
 'ltx25_refine_4k': lambda: ltx_refine('4K'),
 'seedvr2_7b_fp16_x2': lambda: seedvr2('seedvr2_7b_fp16.safetensors', 2),
 'seedvr2_7b_fp16_x4': lambda: seedvr2('seedvr2_7b_fp16.safetensors', 4),
 'seedvr2_7b_sharp_fp16_x4': lambda: seedvr2('seedvr2_7b_sharp_fp16.safetensors', 4),
 'relayvsr_x4_int8': relayvsr,
}
ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8191); ap.add_argument('--only', default=''); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
only = set(filter(None, a.only.split(',')))
for mid, build in MODELS.items():
    if only and mid not in only: continue
    # 8 Dec 2026 (owner: use both cards): the same model may be started by two chains on two servers (8193 card 0+1, 8194 card 1).
    # A claim file stops the second one from re-running it. The first chain to reach a model claims it.
    claim = os.path.join(r'D:\studio_media\tmp', f'jay83_claim_upscale_{mid}')
    if not a.dry:
        try:
            fd = os.open(claim, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(a.port).encode()); os.close(fd)
        except FileExistsError:
            print('SKIP (claimed by port', open(claim).read().strip() + ')', mid, flush=True); continue
    g, img = build()
    g['98'] = {'class_type': 'CreateVideo', 'inputs': {'images': img, 'fps': ['2', 2]}}
    g['99'] = {'class_type': 'SaveVideo', 'inputs': {'video': ['98', 0], 'filename_prefix': f'jay83/a3_upscale/{mid}', 'format': 'auto', 'codec': 'auto'}}
    p = os.path.join(WF_DIR, f'a3_upscale__{mid}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
    print('RUN a3_upscale', mid, flush=True)
    if not a.dry:
        subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', rf'D:\studio_media\output\r2_{a.port}', '--tag', 'upscale_r2', '--job', 'a3_upscale',
                        '--model', mid, '--note', f'src={SRC}'])
