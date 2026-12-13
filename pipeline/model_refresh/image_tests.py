"""JAY-62 image quality test: fixed seeds, approved Hollis/Mosh sheet views, same prompts for every model.
usage: python.exe -I image_tests.py [--port 8190] [--only model1,model2] [--tests t1,t2] [--seeds 620101,620102,620103] [--dry]
Each take goes through take.py (logs seed + full workflow + GPU memory + time to takes.jsonl).
Settings come from the official ComfyUI templates (comfyui_workflow_templates_json 0.1.146) for each model."""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay62_wf'

def block(lead):
    t = open(rf'D:\youtube_channel\characters\{lead}\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[1].strip(), t[3].strip()   # image prompt, fixed negative

HB, HN = block('hollis'); MB, MN = block('mosh')
STYLE = 'Painterly 2D feature-animation style, soft lighting.'
TESTS = {
 # id: (refs, instruction for reference models, prompt for text-only models, negative)
 't1_hollis': (['hollis_turn_front.png', 'hollis_turn_34.png'],
   'The cat woman in image 1 and image 2 is the same character. Keep her design, markings, colours, proportions and outfit exactly. '
   'New shot: full body, three-quarter view, she stands in a small rented apartment hallway holding an envelope and looks annoyed. ' + STYLE,
   HB + '. Full body, three-quarter view, standing in a small rented apartment hallway, holding an envelope, looking annoyed.', HN),
 't2_mosh': (['mosh_turn_front.png', 'mosh_turn_34.png'],
   'The raccoon man in image 1 and image 2 is the same character. Keep his design, markings, colours, proportions and hoodie exactly. '
   'New shot: full body, side view, he tiptoes past a worn couch in a cramped shared living room at night, guilty expression. ' + STYLE,
   MB + '. Full body, side view, tiptoeing past a worn couch in a cramped shared living room at night, guilty expression.', MN),
 't3_both': (['hollis_turn_front.png', 'mosh_turn_front.png'],
   'Two characters: the cat woman from image 1 and the raccoon man from image 2. Keep each design, markings, colours, proportions and outfit exactly; '
   'do not mix their features. New shot: wide full-body shot in a small apartment hallway; she stands on the left holding up a rent notice, '
   'he stands on the right shrugging with an innocent smile. ' + STYLE,
   None, 'logos, text, letters, 3D render, photo, blurry, extra limbs, merged characters, oversaturated, neon'),
 # FLF2V end frame for the video round: an edit of the approved start keyframe (kf_hollis_start = t1 qwen_edit_2511_fp8 s620101).
 't6_endframe': (['kf_hollis_start.png'],
   'Same character, same hallway, same camera and framing, same lighting. She has torn the envelope open and holds the letter up close '
   'with both hands, reading it, ears flat, eyes wide in disbelief. Keep her design, markings, colours, proportions and outfit exactly. ' + STYLE,
   None, 'logos, text, letters on screen, 3D render, photo, blurry, extra limbs, oversaturated'),
 't4_t2i_hollis': ([], None, HB + '. Full body, front view, standing in a small rented apartment hallway, holding an envelope, looking annoyed.', HN),
 # Channel B/C style test (no approved B/C characters yet): original adult premise, no IP, scored by eye on the sample sheet.
 't5_anime': ([], None,
   'Anime illustration, adult woman, 27, office worker, short dark bob haircut, tired eyes, navy blazer over a white blouse, '
   'standing alone at a rainy city bus stop at night, holding her phone and smiling a little at a message, wet street reflecting '
   'shop lights, soft rim light, cinematic wide shot, clean line art, detailed background.',
   'child, loli, chibi, text, watermark, signature, logo, extra fingers, bad hands, deformed, lowres, blurry, 3D render, photo, nsfw'),
 # second B/C prompt (Channel C, motivation): adult man, different light and action, added for the anime-base search (card 520f2e42).
 't7_anime': ([], None,
   'Anime illustration, adult man, 31, food delivery rider, short messy black hair, determined eyes, worn olive rain jacket with a reflective strip, '
   'pushing his bicycle up a steep empty street at dawn, breath visible in cold air, city skyline behind him catching the first orange sunlight, '
   'low angle, dramatic sky, clean line art, detailed background.',
   'child, loli, chibi, text, watermark, signature, logo, extra fingers, bad hands, deformed, lowres, blurry, 3D render, photo, nsfw'),
}
ANIME_TAGS = ('1girl, solo, adult, mature female, office lady, short hair, bob cut, black hair, tired eyes, navy blazer, white shirt, '
              'holding phone, smile, bus stop, night, rain, city, reflections, wide shot, rim lighting, masterpiece, high score, '
              'great score, absurdres')
ANIME_NEG_TAGS = ('child, loli, chibi, lowres, bad anatomy, bad hands, text, error, missing finger, extra digits, cropped, worst quality, '
                  'low quality, low score, bad score, average score, signature, watermark, username, blurry, nsfw')
W, H = 1664, 928

def qwen_edit(unet, clip, refs, text, neg, seed, te_dev='default', vae_dev='default'):
    g = {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': unet, 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': clip, 'type': 'qwen_image', 'device': 'default'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
     '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': te_dev}},
     '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': vae_dev}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
     '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
     '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': text}},
     '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': neg}},
     '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
     '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
           'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
    }
    for i, r in enumerate(refs[:3], 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': f'jay62/{r}'}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]   # positive gets the references; negative is text only
    return g

def qwen_t2i(unet, clip, text, neg, seed, te_dev='default', vae_dev='default'):
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': unet, 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': clip, 'type': 'qwen_image', 'device': 'default'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
     '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': te_dev}},
     '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': vae_dev}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['21', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['21', 0]}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 50, 'cfg': 4.0, 'sampler_name': 'euler',
           'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
    }

def sdxl(ckpt, text, neg, seed, steps=28, cfg=5.0, sampler='euler_ancestral'):
    return {
     '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': ckpt}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['1', 1]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
     '7': {'class_type': 'EmptyLatentImage', 'inputs': {'width': 1344, 'height': 768, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'seed': seed, 'steps': steps, 'cfg': cfg, 'sampler_name': sampler,
           'scheduler': 'normal', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['1', 2]}},
    }

def zimage(text, neg, seed, unet='z_image_bf16.safetensors'):
    return {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': unet, 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
     '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.0}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['2', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['2', 0]}},
     '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 25, 'cfg': 4.0, 'sampler_name': 'res_multistep',
           'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
    }

def moss(text, neg, seed, lora=None, steps=40, cfg=2.5):
    g = {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'moss_image_sft_bf16.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen3.5_9b_bf16.safetensors', 'type': 'moss_image', 'device': 'default'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'flux2-vae_small.safetensors'}},
     '4': {'class_type': 'SkipLayerGuidanceDiTSimple', 'inputs': {'model': ['1', 0], 'double_layers': '', 'single_layers': '22', 'start_percent': 0.0, 'end_percent': 0.5}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['2', 0]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['2', 0]}},
     '7': {'class_type': 'EmptyFlux2LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': steps, 'cfg': cfg, 'sampler_name': 'er_sde',
           'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
    }
    if lora:
        g['10'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': lora, 'strength_model': 1.0}}
        g['4']['inputs']['model'] = ['10', 0]
    return g

def hidream(refs, text, neg, seed):
    g = {
     '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'hidream_o1_image_bf16.safetensors'}},
     '2': {'class_type': 'ModelNoiseScale', 'inputs': {'model': ['1', 0], 'noise_scale': 8.0}},
     '3': {'class_type': 'HiDreamO1PatchSeamSmoothing', 'inputs': {'model': ['2', 0], 'start_percent': 0.8, 'end_percent': 1.0,
           'pattern': 'single_shift', 'passes': 'ramp_2_4', 'blend': 'median', 'strength': 1.0}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['1', 1]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
     '7': {'class_type': 'EmptyHiDreamO1LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '11': {'class_type': 'BasicScheduler', 'inputs': {'model': ['2', 0], 'scheduler': 'normal', 'steps': 40, 'denoise': 1.0}},
     '12': {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'dpmpp_2m_sde_gpu'}},
     '8': {'class_type': 'SamplerCustom', 'inputs': {'model': ['3', 0], 'add_noise': True, 'noise_seed': seed, 'cfg': 5.0,
           'positive': ['5', 0], 'negative': ['6', 0], 'sampler': ['12', 0], 'sigmas': ['11', 0], 'latent_image': ['7', 0]}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['1', 2]}},
    }
    if refs:
        g['10'] = {'class_type': 'HiDreamO1ReferenceImages', 'inputs': {'positive': ['5', 0], 'negative': ['6', 0]}}
        for i, r in enumerate(refs, 1):
            g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': f'jay62/{r}'}}
            g['10']['inputs'][f'images.image_{i}'] = [f'30{i}', 0]
        g['8']['inputs']['positive'] = ['10', 0]; g['8']['inputs']['negative'] = ['10', 1]
    return g

# model id -> (kind, builder)
MODELS = {
 'qwen_edit_2511_fp8':        ('ref', lambda r, t, n, s: qwen_edit('qwen_image_edit_2511_fp8mixed.safetensors', 'qwen_2.5_vl_7b_fp8_scaled.safetensors', r, t, n, s)),
 'qwen_edit_2511_bf16_split': ('ref', lambda r, t, n, s: qwen_edit('qwen_image_edit_2511_bf16.safetensors', 'qwen_2.5_vl_7b.safetensors', r, t, n, s, 'gpu:1', 'gpu:1')),
 'hidream_o1_bf16':           ('ref', lambda r, t, n, s: hidream(r, t, n, s)),
 'qwen_image_fp8':            ('t2i', lambda r, t, n, s: qwen_t2i('qwen_image_fp8_e4m3fn.safetensors', 'qwen_2.5_vl_7b_fp8_scaled.safetensors', t, n, s)),
 'qwen_image_2512_fp8_split': ('t2i', lambda r, t, n, s: qwen_t2i('qwen_image_2512_fp8_e4m3fn.safetensors', 'qwen_2.5_vl_7b.safetensors', t, n, s, 'gpu:1', 'gpu:1')),
 'z_image_bf16':              ('t2i', lambda r, t, n, s: zimage(t, n, s)),
 'hidream_o1_bf16_t2i':       ('t2i', lambda r, t, n, s: hidream([], t, n, s)),
 # anime (t5 only)
 'illustrious_v01':           ('anime', lambda r, t, n, s: sdxl('Illustrious-XL-v0.1.safetensors', ANIME_TAGS, ANIME_NEG_TAGS, s)),
 'animagine_xl40_opt':        ('anime', lambda r, t, n, s: sdxl('animagine-xl-4.0-opt.safetensors', ANIME_TAGS, ANIME_NEG_TAGS, s)),
 'z_anime_base_bf16':         ('anime', lambda r, t, n, s: zimage(t, n, s, 'z-anime-base-bf16.safetensors')),
 'z_image_bf16_anime':        ('anime', lambda r, t, n, s: zimage(t, n, s)),
 # MOSS-Image (Oct 2026, official OpenMOSS; HF search on card 520f2e42). Settings from the official ComfyUI template + card, 40 steps for quality.
 'moss_sft_bf16':             ('anime', lambda r, t, n, s: moss(t, n, s)),
 'moss_sft_bf16_animelora':   ('anime', lambda r, t, n, s: moss(t, n, s, lora='MOSS-Image-Anime-LoRA-ComfyUI.safetensors')),
}

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8190); ap.add_argument('--only', default='')
ap.add_argument('--tests', default=''); ap.add_argument('--seeds', default='620101,620102,620103')
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
only = set(filter(None, a.only.split(','))); tests = set(filter(None, a.tests.split(',')))
for tid, (refs, instr, t2i_prompt, neg) in TESTS.items():
    if tests and tid not in tests: continue
    for mid, (kind, build) in MODELS.items():
        if only and mid not in only: continue
        if kind == 'ref' and not refs: continue
        if kind == 't2i' and tid != 't4_t2i_hollis': continue
        if kind == 'anime' and tid not in ('t5_anime', 't7_anime'): continue
        if tid in ('t5_anime', 't7_anime') and kind != 'anime': continue
        if tid == 't7_anime' and mid in ('illustrious_v01', 'animagine_xl40_opt'): continue  # tag prompts written for t5 only
        text = instr if kind == 'ref' else t2i_prompt
        for seed in map(int, a.seeds.split(',')):
            g = build(refs, text, neg, seed)
            g['99'] = {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay62/{tid}/{mid}_s{seed}'}}
            p = os.path.join(WF_DIR, f'{tid}__{mid}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            cmd = [PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--tag', 'image_r1', '--job', tid, '--model', mid,
                   '--note', f'refs={refs} seed={seed}']
            print('RUN', tid, mid, seed, flush=True)
            if not a.dry:
                subprocess.run(cmd)
