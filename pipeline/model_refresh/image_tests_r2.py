"""JAY-83 image round 2: SenseNova-U1.6 against the current line-up, same tests/seeds/refs as round 1 (image_tests.py).
usage: python.exe -I image_tests_r2.py --port 8191 [--only m1,m2] [--tests t1,t2] [--seeds 620101,620102,620103] [--dry]
Reuses the round-1 tests and builders (the part of image_tests.py before its MODEL table), adds the SenseNova builder and two
no-character tests (background, prop) for job A1b. SenseNova settings follow the official ComfyUI template
image_sensenova_u16_* (templates 0.1.146): plain 'image' task, 50 steps, CFG 4, euler/simple; 8-step LoRA: 8 steps, CFG 1.
The template's optional prompt enhancer (a Qwen-Image-2.1 file, excluded by plan 5.2) is NOT used."""
import argparse, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'image_tests.py'), encoding='utf-8').read().split('# model id -> (kind, builder)')[0]
exec(compile(_src, 'image_tests.py', 'exec'))   # defines PY, TESTS, STYLE, W, H, qwen_edit, qwen_t2i, hidream, ...
WF_DIR = r'D:\studio_media\tmp\jay83_wf'

TESTS['t8_bg'] = ([], None,
  'Interior background plate, no people: a cramped shared apartment living room at night, a worn green couch with a folded blanket, '
  'a small kitchen corner with an old fridge covered in notes, a window with city lights and a half-drawn blind, warm lamp light, '
  'cluttered but cosy, wide shot, eye level. ' + STYLE,
  'people, characters, animals, text, letters, logos, watermark, 3D render, photo, blurry, oversaturated, neon')
TESTS['t9_prop'] = ([], None,
  'Prop study on a plain light grey background, no people: a crumpled rent notice envelope, a ring of three keys with a worn plastic tag, '
  'and a chipped coffee mug, arranged on a small wooden kitchen counter corner, soft studio light, three-quarter top view. ' + STYLE,
  'people, characters, animals, readable text, logos, watermark, 3D render, photo, blurry, oversaturated')

def sensenova(refs, text, neg, seed, ckpt='sensenova_u1.6_8b_mot_bf16.safetensors', lora=None):
    steps, cfg = (8, 1.0) if lora else (50, 4.0)
    g = {
     '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': ckpt}},
     '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['1', 1]}},
     '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['1', 1]}},
     '7': {'class_type': 'EmptyHiDreamO1LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'seed': seed, 'steps': steps, 'cfg': cfg, 'sampler_name': 'euler',
           'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['1', 2]}},
    }
    if lora:
        g['2'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': lora, 'strength_model': 1.0}}
        g['8']['inputs']['model'] = ['2', 0]
    if refs:
        g['10'] = {'class_type': 'HiDreamO1ReferenceImages', 'inputs': {'positive': ['5', 0], 'negative': ['6', 0]}}
        for i, r in enumerate(refs, 1):
            g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': f'jay62/{r}'}}
            g['10']['inputs'][f'images.image_{i}'] = [f'30{i}', 0]
        g['11'] = {'class_type': 'SenseNovaConditioning', 'inputs': {'conditioning': ['10', 0], 'negative': ['10', 1], 'clip': ['1', 1],
                   'task': 'image', 'max_tokens': 1024}}
        g['8']['inputs']['positive'] = ['11', 0]; g['8']['inputs']['negative'] = ['11', 2]
    return g

def qwen21(refs, text, neg, seed, steps=40):
    """Qwen-Image-2.1 bf16 (EVALUATION ONLY: Qwen Research License; owner on JAY-2 7 Dec 2026). Wired as the official templates
    image_qwen_image_2_1_image_edit / _t2i (templates 0.1.146), prompt enhancer OFF (refine_prompt false): TextEncodeQwenImage21
    (refs at their own size, resolution 0) -> QwenImage21Cache(auto) -> KSampler euler/simple, CFG 1 (official path; negative unused),
    40 steps (card: official pipeline about 40-50; template 25). Custom size on (EmptyLatentImage W x H) so every model renders the same
    canvas. Reference syntax per the template: 'image N' in our instructions becomes '<imageN>'. Text encoder and VAE on card 1."""
    import re as _re
    g = {
     '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_2.1_bf16.safetensors', 'weight_dtype': 'default'}},
     '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen3vl_8b_bf16.safetensors', 'type': 'qwen_image', 'device': 'default'}},
     '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_2.1_vae_bf16.safetensors'}},
     '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
     '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
     '4': {'class_type': 'QwenImage21Cache', 'inputs': {'model': ['1', 0], 'device': 'auto', 'dtype': 'default'}},
     '5': {'class_type': 'TextEncodeQwenImage21', 'inputs': {'clip': ['21', 0], 'prompt': _re.sub(r'\bimage (\d+)', r'<image\1>', text),
           'negative_prompt': neg, 'resolution': 0, 'vae': ['22', 0]}},
     '7': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
     '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': steps, 'cfg': 1.0, 'sampler_name': 'euler',
           'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['5', 1], 'latent_image': ['7', 0], 'denoise': 1.0}},
     '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
    }
    for i, r in enumerate(refs, 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': f'jay62/{r}'}}
        g['5']['inputs'][f'images.image_{i}'] = [f'30{i}', 0]
    return g

SN8 = 'sensenova_u1.6_8b_mot_8step_lora_bf16.safetensors'
MODELS = {
 'sensenova_u16_bf16':        ('both', lambda r, t, n, s: sensenova(r, t, n, s)),
 'sensenova_u16_bf16_8step':  ('both', lambda r, t, n, s: sensenova(r, t, n, s, lora=SN8)),
 'qwen_image_21_bf16_EVAL':   ('both', lambda r, t, n, s: qwen21(r, t, n, s)),
 # current line-up, re-run on the same seeds (round 1 had only one bf16 seed)
 'qwen_edit_2511_bf16_split': ('ref', lambda r, t, n, s: qwen_edit('qwen_image_edit_2511_bf16.safetensors', 'qwen_2.5_vl_7b.safetensors', r, t, n, s, 'gpu:1', 'gpu:1')),
 'hidream_o1_bf16':           ('ref', lambda r, t, n, s: hidream(r, t, n, s)),
 'qwen_image_2512_fp8':       ('t2i', lambda r, t, n, s: qwen_t2i('qwen_image_2512_fp8_e4m3fn.safetensors', 'qwen_2.5_vl_7b.safetensors', t, n, s)),
 'qwen_image_2512_bf16':      ('t2i', lambda r, t, n, s: qwen_t2i('qwen_image_2512_bf16.safetensors', 'qwen_2.5_vl_7b.safetensors', t, n, s)),
}
T2I_TESTS = ('t4_t2i_hollis', 't8_bg', 't9_prop')
REF_TESTS = ('t1_hollis', 't2_mosh', 't3_both', 't6_endframe')

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8191); ap.add_argument('--only', default='')
ap.add_argument('--tests', default=','.join(REF_TESTS + T2I_TESTS)); ap.add_argument('--seeds', default='620101,620102,620103')
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
only = set(filter(None, a.only.split(','))); tests = [t for t in a.tests.split(',') if t]
for tid in tests:
    refs, instr, t2i_prompt, neg = TESTS[tid]
    is_ref = tid in REF_TESTS
    for mid, (kind, build) in MODELS.items():
        if only and mid not in only: continue
        if (kind == 'ref' and not is_ref) or (kind == 't2i' and is_ref): continue
        text = instr if is_ref else t2i_prompt
        for seed in map(int, a.seeds.split(',')):
            g = build(refs if is_ref else [], text, neg, seed)
            g['99'] = {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay83/{tid}/{mid}_s{seed}'}}
            p = os.path.join(WF_DIR, f'{tid}__{mid}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            cmd = [PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', rf'D:\studio_media\output\r2_{a.port}', '--tag', 'image_r2', '--job', tid, '--model', mid,
                   '--note', f'refs={refs if is_ref else []} seed={seed}']
            print('RUN', tid, mid, seed, flush=True)
            if not a.dry:
                subprocess.run(cmd)
