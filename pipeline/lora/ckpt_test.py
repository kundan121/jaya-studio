r"""JAY-9 step 6: render test images from each Edit-2511 character-LoRA checkpoint so Continuity QA can pick one.

Same set-up as training and production: Qwen-Image-Edit-2511 with the lead's two v1.0 plain control views as image 1 and 2,
caption format of train_qwen_edit.py ("Image 1 and image 2 show the same character, <trigger>. New shot: ..."), the Bible's
fixed negative, 40 steps, CFG 4.0, shift 3.1, CFGNorm, euler/simple.
Differences from production, so it fits on card 0 alone while card 1 trains: diffusion model fp8mixed (not bf16), text encoder
fp8_scaled on the CPU, 1024x1024. Identical for every checkpoint, so the comparison is fair.
Test shots are NEW (not in the training set) and on a plain light-grey background, so run_qa.py can crop the character
without the vision model (checks 1 and 3 now; checks 4-6 when both cards are free).
'none' = no LoRA (baseline).
usage: python.exe -I ckpt_test.py --lead hollis [--port 8196] [--ckpts none,ws2-000002,...] [--shots 0-5] [--strength 1.0] [--suffix TEXT --variant TAG] [--dry]
Outputs: D:\studio_media\output\jay9_ckpt\<lead>\<ckpt>\<shot>_s<seed>_00001_.png ; every take logged by take.py (tag jay9_ckpt)."""
import argparse, json, os, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
INPUT = r'D:\studio_media\comfyui\input'
WF_DIR = r'D:\studio_media\tmp\jay9_ckpt_wf'
TRIG = {'hollis': 'LEhollis', 'mosh': 'LEmosh'}
PRON = {'hollis': ('She', 'her'), 'mosh': ('He', 'his')}
BG = 'Plain light-grey studio background, nothing else in the frame.'
SHOTS = [  # new shots: none of these pose/view/expression combinations is a training caption
    'full body, side view, {S} walks to the right carrying a takeaway coffee cup, calm expression. ' + BG,
    'waist-up, front view, {S} laughs with one hand raised near {p} cheek. ' + BG,
    'full body, three-quarter back view, {S} looks back over {p} shoulder with a suspicious glance. ' + BG,
    'full body, front view, {S} sits on a plain stool scrolling a phone, bored expression. ' + BG,
    'full body, low angle, three-quarter view, {S} stands with arms crossed and frowns. ' + BG,
    'head and shoulders close-up, three-quarter view, {S} looks surprised with wide eyes. ' + BG,
]
SEED0 = 690101


def negative(lead):
    t = open(rf'D:\youtube_channel\characters\{lead}\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[3].strip()


def stage_controls(lead):
    names = []
    for v in ('turn_front__plain.png', 'turn_34__plain.png'):  # the training controls (run_ws2.json)
        src = rf'D:\studio_media\lora\{lead}\dataset_qa\{v}'
        dst_dir = os.path.join(INPUT, 'jay9ckpt', lead); os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, v)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
        names.append(f'jay9ckpt/{lead}/{v}')
    return names


def graph(lead, ckpt, shot_i, seed, strength=1.0, suffix='', variant=''):
    S, p = PRON[lead]
    text = f'Image 1 and image 2 show the same character, {TRIG[lead]}. New shot: ' + SHOTS[shot_i].format(S=S.lower(), p=p) + (' ' + suffix if suffix else '')
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_fp8mixed.safetensors', 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image', 'device': 'cpu'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}}}
    m = ['1', 0]
    if ckpt != 'none':
        g['6'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': m, 'lora_name': f'{TRIG[lead]}_edit2511_{ckpt}.safetensors'.replace('_edit2511_final', '_edit2511_ws2'), 'strength_model': strength}}
        m = ['6', 0]
    g.update({
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': m, 'shift': 3.1}},
        '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
        '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': text}},
        '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': negative(lead)}},
        '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 1024, 'height': 1024, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
        '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'{lead}/{ckpt}' + (f'@{strength:g}' if strength != 1.0 else '') + (f'+{variant}' if variant else '') + f'/shot{shot_i}_s{seed}'}}})
    for i, r in enumerate(stage_controls(lead), 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]
    return g, text


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--lead', required=True, choices=['hollis', 'mosh']); ap.add_argument('--port', type=int, default=8196)
    ap.add_argument('--ckpts', default='none,ws2-000002,ws2-000004,ws2-000006,ws2-000008,ws2-000010,ws2-000012,final')
    ap.add_argument('--shots', default='0-5'); ap.add_argument('--strength', type=float, default=1.0); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--suffix', default='', help='extra prompt text appended to the shot (e.g. a Bible outfit line)'); ap.add_argument('--variant', default='', help='folder tag for --suffix runs')
    a = ap.parse_args()
    lo, hi = map(int, a.shots.split('-'))
    os.makedirs(WF_DIR, exist_ok=True)
    for shot_i in range(lo, hi + 1):          # shot-major order: a partial run still covers every checkpoint
        for ckpt in a.ckpts.split(','):
            seed = SEED0 + shot_i
            g, text = graph(a.lead, ckpt, shot_i, seed, a.strength, a.suffix, a.variant)
            p = os.path.join(WF_DIR, f'{a.lead}__{ckpt}@{a.strength:g}{a.variant}__shot{shot_i}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
            print('RUN', a.lead, ckpt, shot_i, seed, flush=True)
            if not a.dry:
                subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--outdir', r'D:\studio_media\output\jay9_ckpt', '--tag', 'jay9_ckpt', '--job', f'{a.lead}_shot{shot_i}',
                                '--model', f'edit2511_fp8mixed+{ckpt}@{a.strength:g}' + (f'+{a.variant}' if a.variant else ''), '--keep', '--note', f'JAY-9 LoRA checkpoint test; seed={seed}; {text}'])
