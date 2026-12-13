r"""JAY-9: training clips for the Wan 2.2 I2V character LoRAs (owner card 5c370399 = clips_qa, 8 Dec 2026).
Each clip starts from a QA-kept composite keyframe (composite.py + qa_composites.py) and shows one small, in-character
motion. Continuity QA filters the clips afterwards (qa_wan_clips.py); only kept clips are used for training.

Settings are the approved lineup (pipeline\model_lineup.json "i2v_and_flf2v", JAY-62 / owner card 520f2e42): Wan 2.2
I2V A14B fp16 high + low noise, umt5_xxl fp16, 20 steps split 10/10, cfg 3.5, shift 8, euler/simple, 81 frames at 16 fps.
The frame keeps the keyframe's aspect ratio (no crop, so heads, ears and tails stay in frame), about 832x480 pixels.

usage (comfy env): D:\studio_media\envs\comfy\python.exe -I gen_wan_clips.py --port 8188 --shard 0/2 [--dry] [--lead hollis]
  run one process per per-card server (pipeline\start_servers.ps1: 8188 = card 0, 8189 = card 1), --shard 0/2 and 1/2.
Takes are logged by model_refresh\take.py (takes.jsonl, tag jay9_wan_clips); a clip already in clips.jsonl is skipped.
Outputs: D:\studio_media\output\gpu<N>\jay9_wan\<lead>\... and D:\studio_media\lora\<lead>\wan_clips\clips.jsonl
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
ROOT = r'D:\studio_media\lora'
COMFY_IN = r'D:\studio_media\comfyui\input'
WF_DIR = r'D:\studio_media\tmp\jay9_wan_wf'
N, FPS, SEED0 = 81, 16, 650101
STYLE = 'Static camera, painterly 2D feature-animation style.'
NEG = ('bright saturated colours, overexposed, static, blurry details, subtitles, text, watermark, worst quality, low quality, '
       'jpeg artifacts, ugly, extra fingers, poorly drawn hands, poorly drawn face, deformed, disfigured, extra limbs, fused fingers, '
       'still picture, cluttered background, three legs, walking backwards, 3D render, photo, morphing, flicker, neon')
LEADS = {'hollis': {'trigger': 'LEhollis', 'p': 'her', 's': 'she'}, 'mosh': {'trigger': 'LEmosh', 'p': 'his', 's': 'he'}}
# one small, adult, in-character motion per view; {t} trigger, {p} possessive, {s} subject pronoun.
# Sitting and lying have no composites (composite.py), so they get no clips.
MOTION = {
    'turn_front': '{t} stands in place, shifts {p} weight, glances to one side and back, and blinks.',
    'turn_34': '{t} checks the time on {p} phone, sighs, and puts the phone away.',
    'turn_side': '{t} walks slowly forward across the frame.',
    'turn_back': '{t} looks back over {p} shoulder, then turns to face the camera.',
    'pose_00_running': '{t} keeps running, arms pumping, in a late hurry.',
    'pose_01_jumping': '{t} lands from the jump, wobbles, and catches {p} balance.',
    'pose_02_falling': '{t} falls back onto the floor with a soft bounce and lies there, stunned.',
    'pose_03_slipping': '{t} slips, flails both arms wildly, and just barely stays upright.',
    'pose_04_sneaking': '{t} tiptoes forward slowly, looking left and right.',
    'pose_05_pointing': '{t} points firmly and wags {p} finger, clearly making a point.',
    'pose_06_shrugging': '{t} shrugs, then drops {p} arms with a tired sigh.',
    'pose_07_facepalming': '{t} drags {p} hand slowly down {p} face, exasperated.',
    'pose_08_carrying': '{t} hoists the heavy box higher and staggers a step under its weight.',
    'pose_11_celebrating': '{t} pumps both fists in the air and does a small victory hop.',
    'expr_00_happy': '{t} smiles warmly and nods, ears relaxed.',
    'expr_02_angry': '{t} glares, nostrils flaring, and huffs.',
    'expr_03_surprised': '{t} blinks twice in disbelief, ears shooting up.',
    'expr_07_bored': '{t} rolls {p} eyes and lets out a long, bored sigh.',
    'expr_10_confused': '{t} tilts {p} head and frowns, puzzled.',
    'expr_15_laughing': '{t} laughs, shoulders shaking.',
    'mouth_closed': '{t} talks calmly to someone off-screen, mouth moving naturally.',
    'mouth_rest-smile': '{t} listens, then smiles and answers briefly.',
    'hands': '{t} opens and closes {p} hands slowly, flexing the fingers.',
}


def frame_size(w, h, target=832 * 480):
    """keyframe aspect, about target pixels, sides a multiple of 16"""
    s = (target / (w * h)) ** 0.5
    return max(16, round(w * s / 16) * 16), max(16, round(h * s / 16) * 16)


def graph(prompt, seed, start, w, h, prefix):
    g = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_high_noise_14B_fp16.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_low_noise_14B_fp16.safetensors', 'weight_dtype': 'default'}},
        '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp16.safetensors', 'type': 'wan', 'device': 'default'}},
        '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
        '5': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['1', 0], 'shift': 8.0}},
        '6': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['2', 0], 'shift': 8.0}},
        '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['3', 0]}},
        '8': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['3', 0]}},
        '9': {'class_type': 'LoadImage', 'inputs': {'image': start}},
        '10': {'class_type': 'WanImageToVideo', 'inputs': {'positive': ['7', 0], 'negative': ['8', 0], 'vae': ['4', 0],
               'width': w, 'height': h, 'length': N, 'batch_size': 1, 'start_image': ['9', 0]}},
    }
    common = {'cfg': 3.5, 'sampler_name': 'euler', 'scheduler': 'simple', 'positive': ['10', 0], 'negative': ['10', 1], 'steps': 20}
    g['11'] = {'class_type': 'KSamplerAdvanced', 'inputs': {**common, 'model': ['5', 0], 'add_noise': 'enable', 'noise_seed': seed,
               'latent_image': ['10', 2], 'start_at_step': 0, 'end_at_step': 10, 'return_with_leftover_noise': 'enable'}}
    g['12'] = {'class_type': 'KSamplerAdvanced', 'inputs': {**common, 'model': ['6', 0], 'add_noise': 'disable', 'noise_seed': 0,
               'latent_image': ['11', 0], 'start_at_step': 10, 'end_at_step': 10000, 'return_with_leftover_noise': 'disable'}}
    g['13'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['4', 0]}}
    g['98'] = {'class_type': 'CreateVideo', 'inputs': {'images': ['13', 0], 'fps': FPS}}
    g['99'] = {'class_type': 'SaveVideo', 'inputs': {'video': ['98', 0], 'filename_prefix': prefix, 'format': 'auto', 'codec': 'auto'}}
    return g


def jobs():
    out = []
    for lead, L in LEADS.items():
        qa = json.load(open(os.path.join(ROOT, lead, 'qa_composites.json'), encoding='utf-8'))
        kept, plain = {}, {}
        for it in qa['items']:  # first kept composite per view (backgrounds were assigned in a shuffled cycle)
            if it['kind'] == 'composite' and it['kept'] and it['view'] not in kept:
                kept[it['view']] = it
            if it['kind'] == 'original' and it['kept']:
                plain[it['view']] = dict(it, background='plain')
        for view, tmpl in MOTION.items():
            # no composite passed QA (e.g. Hollis's action poses, CLIP < 0.80 on busy backgrounds): start from the
            # QA-passed original on plain grey, so the core slapstick motions are not lost
            it = kept.get(view) or plain.get(view)
            if it is None:
                print('no QA-passed keyframe, skipped:', lead, view, flush=True)
                continue
            if view not in kept:
                print('plain original used:', lead, view, flush=True)
            cap = tmpl.format(t=L['trigger'], p=L['p'], s=L['s'])
            out.append({'lead': lead, 'view': view, 'background': it['background'], 'keyframe': it['file'],
                        'caption': cap, 'prompt': f'{cap} {STYLE}', 'seed': SEED0 + len(out)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, required=True)
    ap.add_argument('--shard', default='0/1')
    ap.add_argument('--lead')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    k, n = map(int, a.shard.split('/'))
    gpu = {8188: 0, 8189: 1}.get(a.port)
    if gpu is None:
        sys.exit('use a per-card server: 8188 or 8189')
    os.makedirs(WF_DIR, exist_ok=True)
    for i, j in enumerate(jobs()):  # seeds are fixed by position over both leads
        if i % n != k or (a.lead and j['lead'] != a.lead):
            continue
        cdir = os.path.join(ROOT, j['lead'], 'wan_clips')
        os.makedirs(cdir, exist_ok=True)
        log = os.path.join(cdir, 'clips.jsonl')
        done = {r['id'] for r in map(json.loads, open(log, encoding='utf-8')) if r.get('status') == 'success'} if os.path.exists(log) else set()
        cid = f"{j['view']}__{j['background']}__s{j['seed']}"
        if cid in done:
            continue
        w0, h0 = Image.open(j['keyframe']).size
        w, h = frame_size(w0, h0)
        start = f"jay9_wan/{j['lead']}_{os.path.basename(j['keyframe'])}"
        os.makedirs(os.path.join(COMFY_IN, 'jay9_wan'), exist_ok=True)
        shutil.copyfile(j['keyframe'], os.path.join(COMFY_IN, start))
        prefix = f"jay9_wan/{j['lead']}/{cid}"
        g = graph(j['prompt'], j['seed'], start, w, h, prefix)
        wf = os.path.join(WF_DIR, f"{j['lead']}__{cid}.json")
        json.dump(g, open(wf, 'w', encoding='utf-8'), indent=1)
        print('RUN', j['lead'], cid, f'{w}x{h}', flush=True)
        if a.dry:
            continue
        r = subprocess.run([PY, '-I', TAKE, wf, '--port', str(a.port), '--tag', 'jay9_wan_clips', '--job', f"{j['lead']}/{j['view']}",
                            '--model', 'wan22_i2v_fp16', '--outdir', rf'D:\studio_media\output\gpu{gpu}',
                            '--note', f"JAY-9 LoRA clip; keyframe={j['keyframe']} seed={j['seed']}"], capture_output=True, text=True)
        rec = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'status': 'error', 'stderr': r.stderr[-1500:]}
        outs = [o for o in rec.get('outputs', []) if o.get('sha256')]
        with open(log, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'id': cid, **j, 'width': w, 'height': h, 'frames': N, 'fps': FPS, 'status': rec.get('status'),
                                'video': outs[0]['path'] if outs else None, 'sha256': outs[0]['sha256'] if outs else None,
                                'wall_s': rec.get('wall_s'), 'error': rec.get('error') or rec.get('stderr')}) + '\n')
        print('  ->', rec.get('status'), rec.get('wall_s'), flush=True)


if __name__ == '__main__':
    main()
