r"""JAY-9 LoRA training: empty backgrounds for compositing the Bible views (owner card 7df1577a, 7 Dec 2026).

Qwen-Image-2512 fp8 (approved for backgrounds and props, never a lead; model_lineup.json images_prompt_only),
50 steps, CFG 4.0, text encoder and VAE on card 1. Original adult settings from Channel A (rent, work, flat-share);
no people, no characters, no text. Every take goes through model_refresh\take.py (seed, workflow, checksums ->
takes.jsonl, tag jay9_lora_bg). Output: D:\studio_media\output\mr8190\jay9_lora_bg\
usage: python.exe -I gen_backgrounds.py [--port 8190] [--dry]
"""
import argparse
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay9_lora_bg_wf'
STYLE = ('Painterly 2D feature-animation background painting, soft lighting, empty scene with no people, no characters, '
         'no animals, no text, no signs with letters, no logos.')
NEG = 'people, person, character, animal, cat, raccoon, text, letters, words, logo, watermark, signature, 3D render, photo, blurry'
# key: (caption words used in training captions, scene prompt)
SCENES = {
    'hallway': ('apartment hallway background', 'A narrow hallway of a small rented apartment, worn wooden floor, scuffed cream walls, a closed front door, a coat hook.'),
    'kitchen': ('small kitchen background', 'A cramped shared kitchen in a rented flat, a stack of dishes by the sink, a kettle, a small window, tired tiles.'),
    'living_room': ('living room background', 'A small flat-share living room, a worn couch, a coffee table with mugs, a lamp, a radiator under the window.'),
    'laundromat': ('laundromat background', 'An empty neighbourhood laundromat at night, a row of washing machines, plastic chairs, fluorescent light.'),
    'office': ('office background', 'An open-plan office in the evening, empty desks with monitors, office chairs, a water cooler, city lights outside.'),
    'stairwell': ('stairwell background', 'The stairwell of an old apartment block, concrete stairs, a metal handrail, a dim wall lamp, letterboxes on the wall.'),
    'street_night': ('city street at night background', 'An empty city pavement at night, shop fronts with dark windows, a lamp post, wet asphalt reflecting light.'),
    'bus_stop': ('bus stop background', 'An empty bus shelter on a quiet street in the morning, a bench, a timetable panel with no readable text, trees.'),
    'rooftop': ('rooftop background', 'The flat rooftop of an apartment block at sunset, water tanks, an antenna, a low wall, city skyline behind.'),
    'convenience_store': ('convenience store background', 'The inside of a small late-night corner shop, shelves of plain unbranded snacks, a fridge, a counter.'),
    'bedroom': ('small bedroom background', 'A small rented bedroom, an unmade single bed, a clothes rail, a desk with a laptop, a window with blinds.'),
    'balcony': ('balcony background', 'A narrow apartment balcony in the afternoon, a potted plant, a folding chair, laundry on a rack, neighbouring buildings.'),
}
W, H = 1328, 1328
SEED0 = 630101


def wf(text, seed):
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_2512_fp8_e4m3fn.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
        '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
        '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
        '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['21', 0]}},
        '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['21', 0]}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 50, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    os.makedirs(WF_DIR, exist_ok=True)
    keys = list(SCENES)
    for i, k in enumerate(keys):
        seed = SEED0 + i
        g = wf(SCENES[k][1] + ' ' + STYLE, seed)
        g['99'] = {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay9_lora_bg/{k}_s{seed}'}}
        p = os.path.join(WF_DIR, f'{k}__{seed}.json')
        json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', k, seed, flush=True)
        if not a.dry:
            # --keep: the model stays loaded between scenes; the last take frees the server
            cmd = [PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay9_lora_bg', '--job', k, '--model', 'qwen_image_2512_fp8_split',
                   '--note', f'JAY-9 LoRA background {k} seed={seed}'] + (['--keep'] if i < len(keys) - 1 else [])
            subprocess.run(cmd)
