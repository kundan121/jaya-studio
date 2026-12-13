r"""JAY-9: test each Bible's canonical prompt block (section 7) on the approved keyframe model.

Approved line-up (pipeline\model_lineup.json, JAY-62, owner card 520f2e42): Channel A keyframes are made by
Qwen-Image-Edit-2511 bf16 from the approved model-sheet views, text encoder and VAE on card 1, 40 steps, CFG 4.0,
shift 3.1, CFGNorm. JAY-62 already tested the block prompt-only (no model keeps the palette without a LoRA), so this
test asks the open question: in the reference-edit route, does the canonical block help or hurt against the plain
"keep the design" instruction JAY-62 used? Same refs, scenes, negative (the Bible's fixed negative) and seeds.

  instr  JAY-62 instruction (baseline; seed 620101 bf16 already rendered by JAY-62, so only 620102 here)
  block  the canonical block, copied exactly, as the character description + the same scene sentence

usage: python.exe -I prompt_block_test.py [--port 8190] [--dry]
Each take goes through model_refresh\take.py (seed, full workflow, time, GPU memory, output sha256 -> takes.jsonl,
tag jay9_promptblock). Outputs: D:\studio_media\output\mr8190\jay9pb\<test>\. Score with
  model_refresh\score_images.py --root D:\studio_media\output\mr8190\jay9pb --out D:\studio_media\logs\continuity_qa\prompt_block_scores.jsonl
"""
import argparse
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay9pb_wf'
W, H = 1664, 928
STYLE = 'Painterly 2D feature-animation style, soft lighting.'


def block(lead):
    t = open(rf'D:\youtube_channel\characters\{lead}\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[1].strip(), t[3].strip()  # image prompt, fixed negative


HB, HN = block('hollis')
MB, MN = block('mosh')
SCENE = {
    'hollis': 'New shot: full body, three-quarter view, she stands in a small rented apartment hallway holding an envelope and looks annoyed.',
    'mosh': 'New shot: full body, side view, he tiptoes past a worn couch in a cramped shared living room at night, guilty expression.',
}
TESTS = {
    # test dir: (lead, refs, negative, {variant: prompt})
    't1_hollis': ('hollis', ['hollis_turn_front.png', 'hollis_turn_34.png'], HN, {
        'instr': 'The cat woman in image 1 and image 2 is the same character. Keep her design, markings, colours, proportions and '
                 'outfit exactly. ' + SCENE['hollis'] + ' ' + STYLE,
        'block': 'Image 1 and image 2 show the same character: ' + HB + '. Keep her exactly as in the images. ' + SCENE['hollis'],
    }),
    't2_mosh': ('mosh', ['mosh_turn_front.png', 'mosh_turn_34.png'], MN, {
        'instr': 'The raccoon man in image 1 and image 2 is the same character. Keep his design, markings, colours, proportions and '
                 'hoodie exactly. ' + SCENE['mosh'] + ' ' + STYLE,
        'block': 'Image 1 and image 2 show the same character: ' + MB + '. Keep him exactly as in the images. ' + SCENE['mosh'],
    }),
}
RUNS = [('instr', 620102), ('block', 620101), ('block', 620102)]


def qwen_edit(refs, text, neg, seed):
    """Approved final settings (model_lineup.json keyframes_channel_A.final), same graph as JAY-62 image_tests.py."""
    g = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_bf16.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
        '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
        '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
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
    for i, r in enumerate(refs, 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': f'jay62/{r}'}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]
    return g


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--runs', default='', help='variant:seed,... (default: RUNS); e.g. instr:620101')
    a = ap.parse_args()
    if a.runs:
        RUNS = [(v, int(s)) for v, s in (x.split(':') for x in a.runs.split(','))]
    os.makedirs(WF_DIR, exist_ok=True)
    for tid, (lead, refs, neg, prompts) in TESTS.items():
        for var, seed in RUNS:
            g = qwen_edit(refs, prompts[var], neg, seed)
            mid = f'qwen_edit_2511_bf16_{var}'
            g['99'] = {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay9pb/{tid}/{mid}_s{seed}'}}
            p = os.path.join(WF_DIR, f'{tid}__{mid}__{seed}.json')
            json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            cmd = [PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay9_promptblock', '--job', tid, '--model', mid,
                   '--keep', '--note', f'JAY-9 canonical prompt-block test; refs={refs} seed={seed} variant={var}']
            print('RUN', tid, mid, seed, flush=True)
            if not a.dry:
                subprocess.run(cmd)
