r"""JAY-79 keyframes, step 3 of 3 ("harmonise"): one Edit-2511 pass over the step-2 composite (e05_place.py) that keeps the
characters and the set as they are, matches the room light on the characters, adds soft contact shadows and blends the matte
edges, and adds the set props the shot list puts in the scene (e.g. the caddy on the shelf), never a character change.

Model: Qwen-Image-Edit-2511 bf16 (model_lineup "final"), 40 steps, CFG 4, shift 3.1, CFGNorm, euler/simple, text encoder + VAE on
card 1, the LoRAs of the leads in the shot (asset_register), the composite as image 1, output at the composite's size.
Prompt: Hollis's canonical block (copied exactly) and/or Mosh's plain instruction (copied exactly, image numbers -> "image 1"),
then the keep / blend instruction and the shot's prop line. Negatives: the leads' fixed negatives (two-lead: cross terms out,
as e05_keyframes.negative).
Output: D:\studio_media\output\mr8190\jay79_kf\<t1|t2|t3>_<KF>\<KF>_h_s<seed>_00001_.png (score_images.py folders);
takes logged by take.py (tag jay79_harm).
usage: python.exe -I e05_harmonise.py --kf K03a --comp <composite.png> [--seeds 2] [--seed-offset 0] [--dry]
"""
import argparse, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e05_keyframes import hollis_block, mosh_plain, negative, LORA, TAKE, PY, INPUT, FOLDER, KF

WF_DIR = r'D:\studio_media\tmp\jay79_harm_wf'
CADDY = ('a small open warm-grey plastic shower caddy with a handle, holding a cream towel roll and three plain unlabelled bottles, with a plain '
         'charcoal over-ear headset with no logo resting on top')
PROPS = {
    'K08a': 'Add a muffin in a paper case in mid-air just above the sink, falling into it. The tap lever stays on the cold side.',
    'K03a': f'Add {CADDY} standing on the shelf at the bottom edge of the frame, in front of the washbasin.',
    'K04a': f'Add {CADDY} standing on the shelf at the bottom edge of the frame, in front of the washbasin.',
}
KEEPTXT = ('Edit image 1: keep {who} exactly as {pron} in image 1: the same design, markings, colours, proportions, pose, expression, size and '
           'position. Keep the room exactly as it is: the same camera, framing, walls, floor, objects and painted style. Blend {obj} naturally into '
           'the room: match the warm room light and colour on {obj}, soft painted shading, soft contact shadows where {pron2} the floor, '
           'no light outline or halo around {obj}.')


def prompt(kf):
    leads = KF[kf][0]
    if leads == ['hollis']:
        head = hollis_block() + '. Image 1 shows LEhollis.'
        keep = KEEPTXT.format(who='LEhollis', pron='she is', obj='her', pron2='she touches')
    elif leads == ['mosh']:
        head = mosh_plain().replace('in image 1 and image 2', 'in image 1') + ' He is LEmosh.'
        keep = KEEPTXT.format(who='LEmosh', pron='he is', obj='him', pron2='he touches')
    else:
        head = hollis_block() + '. Image 1 shows LEhollis and LEmosh. ' + mosh_plain().replace('in image 1 and image 2', 'in image 1') + ' He is LEmosh.'
        keep = KEEPTXT.format(who='both characters', pron='they are', obj='them', pron2='they touch')
    return ' '.join(x for x in (head, keep, PROPS.get(kf, ''), 'Painterly 2D feature-animation style.') if x)


def graph(kf, comp, seed):
    from PIL import Image
    leads = KF[kf][0]
    w, h = Image.open(comp).size
    dst = os.path.join(INPUT, 'jay79', 'comp', os.path.basename(comp)); os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(comp, dst)
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_bf16.safetensors', 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
         '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
         '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}}}
    m = ['1', 0]
    for i, lead in enumerate(leads):
        g[f'6{i}'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': m, 'lora_name': LORA[lead][0], 'strength_model': LORA[lead][1]}}
        m = [f'6{i}', 0]
    g.update({
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': m, 'shift': 3.1}},
        '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
        '30': {'class_type': 'LoadImage', 'inputs': {'image': 'jay79/comp/' + os.path.basename(comp)}},
        '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'image1': ['30', 0], 'prompt': prompt(kf)}},
        '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'image1': ['30', 0], 'prompt': negative(leads)}},
        '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': w, 'height': h, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
        '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay79_kf/{FOLDER[tuple(leads)]}_{kf}/{kf}_h_s{seed}'}}})
    return g


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190); ap.add_argument('--kf', required=True); ap.add_argument('--comp', required=True)
    ap.add_argument('--seeds', type=int, default=2); ap.add_argument('--seed-offset', type=int, default=0); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    jobs = [860000 + 1000 * list(KF).index(a.kf) + a.seed_offset + i for i in range(a.seeds)]
    for n, seed in enumerate(jobs):
        g = graph(a.kf, a.comp, seed); wf = os.path.join(WF_DIR, f'{a.kf}__{seed}.json'); json.dump(g, open(wf, 'w', encoding='utf-8'), indent=1)
        print('RUN', a.kf, seed, flush=True)
        if a.dry:
            print(g['10']['inputs']['prompt']); continue
        leads = KF[a.kf][0]
        subprocess.run([PY, '-I', TAKE, wf, '--port', str(a.port), '--tag', 'jay79_harm', '--job', a.kf,
                        '--model', 'edit2511_bf16_split+' + '+'.join(f'{l}_{LORA[l][0].split("_")[-1][:-12]}@{LORA[l][1]:g}' for l in leads),
                        '--outdir', rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 keyframe harmonise {a.kf} seed={seed} comp={a.comp}']
                       + (['--keep'] if n < len(jobs) - 1 else []))
