r"""JAY-79 (E05 pilot): start / end keyframes for A-S1-E05 "The Queue" (shot list JAY-77 rev 1, sections 4 and 7).

Model (model_lineup.json keyframes_channel_A "final"): Qwen-Image-Edit-2511 bf16, text encoder qwen_2.5_vl_7b (bf16) and VAE
on card 1, 40 steps, CFG 4.0, shift 3.1, CFGNorm, euler/simple, 928x1664 (9:16). Production LoRAs (asset_register
lora:hollis:edit2511 = ws2-000012, lora:mosh:edit2511 = ws2), loaded only for the leads in the shot.
References (max 3 images in TextEncodeQwenImageEditPlus):
  one lead:  image 1 = turnaround front (Mosh: production control A), image 2 = closest v1.0 pose/expression view (plain),
             image 3 = the locked set plate for the set-up and state;
  two leads: image 1 = Hollis front, image 2 = Mosh control A, image 3 = plate.
Prompt rule (Bibles 7, no freehand description): Hollis = her canonical block copied exactly; Mosh = his plain edit
instruction copied exactly (for two-lead keyframes only the image numbers change, "image 1 and image 2" -> "image 2"); then
the staging (position, pose, expression, props, scale) from the shot list. Both Bibles' fixed negatives for the leads in shot.
Plates: D:\studio_media\sets\<plate>.png (locked; the native-size copy is the reference, see PLATE_FILES).
Server: dual-GPU ComfyUI 8190 (start_dual.ps1 -NoSage) with extra_model_paths_lora_ckpt.yaml for the LoRA folders.
Every take via model_refresh\take.py, tag jay79_kf. Output folder names follow score_images.py: t1_* Hollis, t2_* Mosh,
t3_* both, so Continuity QA can run on the folder (--root D:\studio_media\output\mr8190\jay79_kf).
usage: python.exe -I e05_keyframes.py --kf K03a,K08a [--seeds 4] [--seed-offset 0] [--extra TEXT] [--dry]
"""
import argparse, hashlib, json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
INPUT = r'D:\studio_media\comfyui\input'
WF_DIR = r'D:\studio_media\tmp\jay79_kf_wf'
W, H = 928, 1664
CHAR = r'D:\youtube_channel\characters'


def bible_block(lead, idx):
    """idx 1 = canonical image prompt / plain instruction, 3 = fixed negative (code-fenced blocks in 70_prompt_block.md)."""
    t = open(rf'{CHAR}\{lead}\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[idx].strip()


def hollis_block():
    t = open(rf'{CHAR}\hollis\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[1].strip()          # canonical image prompt


def mosh_plain():
    t = open(rf'{CHAR}\mosh\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[1].strip()          # plain instruction for edited keyframes


def neg(lead):
    t = open(rf'{CHAR}\{lead}\bible_draft\70_prompt_block.md', encoding='utf-8').read().split('```')
    return t[5 if lead == 'mosh' else 3].strip()


# Two-lead keyframes: each lead's fixed negative applies, minus the terms that describe the OTHER lead's locked design
# (Hollis's "grey fur" is Mosh's fur; Mosh's "slim body" and "trousers" are Hollis's build and outfit). Single-lead keyframes use the negative unchanged.
CROSS = {'hollis': ['grey fur'], 'mosh': ['slim body', 'trousers']}   # Hollis wears ink-black trousers


def negative(leads):
    out = []
    for l in leads:
        terms = [s.strip() for s in neg(l).split(',')]
        if len(leads) > 1:
            terms = [s for s in terms if s not in CROSS[l]]
        out += [s for s in terms if s not in out]
    return ', '.join(out)


LORA = {'hollis': ('LEhollis_edit2511_ws2-000012.safetensors', 1.0), 'mosh': ('LEmosh_edit2511_ws2.safetensors', 1.0)}
FRONT = {'hollis': 'jay9ckpt/hollis/turn_front__plain.png', 'mosh': 'jay9ckpt/mosh_ctrlA/turn_front.png'}
CTRL_A_SHA = 'daf3192c24047328e99112e4318fdeabecf94f9522a75e9d04ca55e3b76e80f0'
PLATE_DIR = r'D:\studio_media\sets'
SCALE = 'LEmosh is much shorter than LEhollis: the tips of his ears reach only her lower ribs.'
CADDY = ('a small open warm-grey plastic shower caddy with a handle, holding a cream towel roll and three plain unlabelled bottles, '
         'with a plain charcoal over-ear headset with no logo resting on top')
MUFFIN = 'a muffin in a paper case'
SODDEN = 'a sodden, dark, sagging, dripping muffin in a paper case'
BRUSH = 'a teal toothbrush'
BASIN = ('stands on the bathroom floor on the far side of the washbasin, one step behind it, facing the camera; the washbasin and the '
         'shelf at the bottom of the frame are in front of her and hide her body below the waist, so her legs and feet are not visible')
KEEP = ('Edit image 3: keep the room, the camera angle, the framing, the perspective and the lighting of image 3 exactly as they are, '
        'and add {who} to it.')
TAIL = 'Painterly 2D feature-animation style, matching the painted background.'

# id: (leads, plate, second view per lead (single-lead keyframes), staging)
KF = {
    'K01': (['hollis', 'mosh'], 'HALL-2', {}, f'Both characters are wedged side by side in the bathroom doorway, jammed between the left and right jambs, straining forward toward the camera, full figures. LEhollis on the right, standing side-on with her cheek pressed against the right jamb, holding {CADDY} high above her head in both hands, gritted teeth, determined. LEmosh on the left, wedged at her hip, cheeks puffed out, {MUFFIN} tucked under one arm and {BRUSH} clenched upright in his other fist. {SCALE} Both faces in the upper two thirds of the frame.'),
    'K01b': (['hollis', 'mosh'], 'HALL-2', {}, f'Both characters are wedged side by side in the bathroom doorway, jammed between the left and right jambs, straining forward toward the camera, full figures, faces pressed even tighter, eyes squeezed with effort. LEhollis on the right, standing side-on with her cheek squashed against the right jamb, holding {CADDY} high above her head in both hands, gritted teeth. LEmosh on the left, wedged at her hip, cheeks puffed out, {MUFFIN} tucked under one arm and {BRUSH} clenched upright in his other fist. {SCALE} Both faces in the upper two thirds of the frame.'),
    'K02a': (['hollis', 'mosh'], 'HALL-1', {}, f'At the far end of the hallway, both characters are seen from behind, small in the frame, wedged side by side in the open bathroom doorway, straining to get through: LEhollis in the left half of the doorway, LEmosh in the right half at her hip with his bushy ringed tail toward the camera. {SCALE} The runner lies straight.'),
    'K02b': (['mosh'], 'HALL-1', {'mosh': 'pose_09_sitting'}, 'LEmosh sits on his rump on the runner in the middle of the hallway, legs out in front of him, facing the camera, dazed, blinking. The bathroom doorway at the far end is empty.'),
    'K03a': (['hollis'], 'BATH-1', {'hollis': 'expr_05_smug'}, f'LEhollis {BASIN}. She holds one finger up beside her face, smug, eyes half-lidded. {CADDY[0].upper() + CADDY[1:]} sits on the shelf at the bottom edge of the frame, in front of her.'),
    'K03b': (['hollis'], 'BATH-1b', {'hollis': 'turn_34'}, 'LEhollis has turned three-quarter to the right toward the shower dial on the right wall, one hand on the dial with its pointer exactly on the red dot, looking back over her shoulder at the camera, smug. The shower caddy sits on the shelf at the bottom edge of the frame.'),
    'K04a': (['hollis'], 'BATH-1b', {'hollis': 'expr_05_smug'}, f'LEhollis {BASIN}. Two fingers raised beside her face, prim and pleased with herself. {CADDY[0].upper() + CADDY[1:]} sits on the shelf at the bottom edge of the frame.'),
    'K04b': (['hollis'], 'BATH-1c', {'hollis': 'expr_00_happy'}, f'LEhollis {BASIN}. A small satisfied nod, eyes closed contentedly. Along the shelf at the bottom edge of the frame stands a neat row graded by height: three plain unlabelled bottles, a cream towel roll, a charcoal over-ear headset at the end, and {MUFFIN} last.'),
    'K06a': (['hollis'], 'BATH-1c', {'hollis': 'expr_10_confused'}, f'LEhollis stands in three-quarter view, looking down and back toward the closed bathroom door at the back left, one brow raised. In the gap under that door, the white bristles of {BRUSH} poke through from the hallway.'),
    'K07a': (['hollis', 'mosh'], 'HALL-1d', {}, f'At the far end of the hallway the bathroom door is open a crack and LEhollis leans out of the gap, holding {MUFFIN} up in one hand, prim triumph. In the middle of the hallway LEmosh stands on the runner with his back to the camera, waiting, his bushy ringed tail toward the camera. {SCALE}'),
    'K07b': (['hollis', 'mosh'], 'HALL-1d', {}, f'At the far end of the hallway LEhollis stands in the cracked bathroom doorway, empty-handed, one arm still raised from a throw. In the foreground LEmosh runs toward the camera along the runner, greedy wide eyes, mouth open. {SCALE}'),
    'K08a': (['mosh'], 'KIT-1', {'mosh': 'expr_09_excited'}, f'LEmosh stands on the kitchen floor in front of the counter, just to the right of the sink, side-on to the camera and facing the sink, his chest level with the counter top, delighted, both paws raised; {MUFFIN} is in mid-air above the sink, falling toward it. The tap lever is on the cold side.'),
    'K08b': (['mosh'], 'KIT-1b', {'mosh': 'expr_00_happy'}, f'LEmosh stands on the kitchen floor in front of the counter, just to the right of the sink, side-on to the camera, his chest level with the counter top, holding {SODDEN} in one paw, happy and unbothered. The tap lever is on the hot side, hot water gushes into the sink and a plume of steam rises.'),
    'K09a': (['hollis'], 'BATH-1c', {'hollis': 'expr_05_smug'}, f'LEhollis {BASIN}. Three fingers raised beside her face, a thin wisp of steam in the room behind her.'),
    'K09b': (['hollis'], 'BATH-1c', {'hollis': 'expr_10_confused'}, 'LEhollis stands by the shower at the back right, has just pulled one hand back from a weak, thin spray, and squints suspiciously at the shower dial on the right wall.'),
    'K10a': (['mosh'], 'HALL-1b', {'mosh': 'turn_back'}, f'LEmosh runs away from the camera down the middle of the hallway along the straight runner, mid-stride, seen from behind, {SODDEN} in one paw, his bushy ringed tail toward the camera. The bathroom door at the far end is closed.'),
    'K10b': (['mosh'], 'HALL-1c', {'mosh': 'pose_11_celebrating'}, 'LEmosh stands near the far end of the hallway just after a skid, facing the camera, arms windmilling, a joyful grin; the runner is rucked into a crooked fold whose point aims at the closed bathroom door.'),
    'K11a': (['hollis'], 'HALL-3c', {'hollis': 'turn_side'}, 'The bathroom door is open a crack. In the narrow gap, low near the floor, one lime-green eye of LEhollis peeks out, and the long dark-brown tip of her tail pokes out of the gap beside it. In the foreground the rucked runner.'),
    'K11b': (['hollis'], 'HALL-3d', {'hollis': 'pose_09_sitting'}, 'LEhollis crouches on the floor in front of the bathroom door, both hands flat on the end of the perfectly straight runner, squaring it, a serene closed-eye smile, seen from floor level.'),
    'K12a': (['hollis', 'mosh'], 'HALL-2', {}, f'LEmosh enters at the left edge of the frame close to the camera, walking toward the camera, grinning, his whole figure in frame. Behind him, down the bright hallway beyond the doorway, LEhollis kneels on the runner, small in the frame, looking down at it.'),
    'K12b': (['mosh'], 'HALL-2b', {'mosh': 'expr_00_happy'}, 'LEmosh stands close to the camera, facing it, a wide toothy grin. Behind him the bathroom door is shut.'),
    'K13a': (['mosh'], 'BATH-1c', {'mosh': 'expr_13_smirking'}, f'LEmosh stands at the round shower dial on the right wall, one paw on the dial with its pointer at the red dot, eyes gleaming with greedy glee, {SODDEN} in his other paw.'),
    'K13b': (['mosh'], 'BATH-1d', {'mosh': 'pose_11_celebrating'}, f'LEmosh stands in the shower tray at the back right, head and arms under a strong spray of water from the hand shower, {SODDEN} held high in one paw, blissful closed eyes. The dial pointer is turned all the way to its end stop.'),
    'K15a': (['mosh'], 'KIT-2-close@v2', {'mosh': 'hands'}, 'Only one dark-brown raccoon paw with a little warm-grey forearm fur and the pushed-up mustard hoodie cuff enters from the right edge of the frame, holding a plain black marker toward the blank board.'),
    'K15b': (['mosh'], 'KIT-2b', {'mosh': 'hands'}, 'Only one dark-brown raccoon paw with a little warm-grey forearm fur and the pushed-up mustard hoodie cuff withdraws at the right edge of the frame, holding a plain black marker.'),
    'K16a': (['hollis', 'mosh'], 'HALL-1', {}, f'At the far end of the hallway LEmosh stands in the open bathroom doorway holding {CADDY} out at arm\'s length with both paws, the caddy sloppily repacked and the headset askew, a sheepish half smile. In the hallway in front of him LEhollis stands facing him in three-quarter back view, arms folded, affronted. {SCALE}'),
    'K16b': (['hollis', 'mosh'], 'HALL-1', {}, f'Near the far end of the hallway LEhollis holds {CADDY} against her chest in one arm and straightens the headset on top with her other hand, prim. LEmosh stands in the open bathroom doorway behind her, paws empty. {SCALE}'),
    'K17a': (['hollis', 'mosh'], 'HALL-1', {}, f'Both characters stand in the middle of the hallway on the runner, facing each other in profile, narrowed eyes locked: LEhollis on the left holding {CADDY} high, LEmosh on the right with {MUFFIN} tucked under one arm and {BRUSH} in his fist. {SCALE}'),
    'K17b': (['hollis', 'mosh'], 'HALL-1', {}, f'Each character stands with their back to their own bedroom door near the far end of the hallway, still glaring at each other across it: LEhollis at the door in the left wall, holding {CADDY} high; LEmosh at the door in the right wall, {MUFFIN} tucked under one arm and {BRUSH} in his fist. {SCALE}'),
    'K18a': (['hollis', 'mosh'], 'HALL-2', {}, f'Both characters charge in toward the doorway from the edges of the frame, mid-run, only partly in frame: LEhollis entering from the right edge holding {CADDY} high, LEmosh entering from the left edge with {MUFFIN} under one arm and {BRUSH} in his fist. {SCALE}'),
}
FOLDER = {('hollis',): 't1', ('mosh',): 't2', ('hollis', 'mosh'): 't3'}


def plate_ref(plate):
    """The plate is copied into the ComfyUI input folder once, checked against its locked sha256."""
    lock = json.load(open(os.path.join(PLATE_DIR, 'plates.json'), encoding='utf-8'))[plate]
    src = lock['ref_path']
    got = hashlib.sha256(open(src, 'rb').read()).hexdigest()
    if got != lock['ref_sha256']:
        raise SystemExit(f'{src}: sha256 {got} is not the locked plate reference {lock["ref_sha256"]}')
    dst = os.path.join(INPUT, 'jay79', os.path.basename(src))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or hashlib.sha256(open(dst, 'rb').read()).hexdigest() != got:
        import shutil; shutil.copy2(src, dst)
    return 'jay79/' + os.path.basename(src)


def view_ref(lead, view):
    src = rf'D:\studio_media\lora\{lead}\dataset_qa\{view}__plain.png'
    dst = os.path.join(INPUT, 'jay79', 'views', lead, f'{view}__plain.png')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        import shutil; shutil.copy2(src, dst)
    return f'jay79/views/{lead}/{view}__plain.png'


def prompt(kf, extra='', order='plate-first'):
    """order 'refs-first': character views = images 1-2, plate = image 3 (pilot 13 Dec: the turnaround pose and control A's flat
    background leaked into the set). 'plate-first': plate = image 1 (the canvas), character views = images 2-3. Only the image
    numbers in the Bible wording change, never the description."""
    leads, plate, views, staging = KF[kf]
    P, A, B = ('image 1', 'image 2', 'image 3') if order == 'plate-first' else ('image 3', 'image 1', 'image 2')
    keep = KEEP.replace('image 3', P)
    if leads == ['hollis']:
        head = hollis_block() + f'. {A[0].upper() + A[1:]} and {B} show LEhollis. ' + keep.format(who=f'LEhollis, exactly as in {A} and {B}')
    elif leads == ['mosh']:
        head = mosh_plain().replace('in image 1 and image 2', f'in {A} and {B}') + ' He is LEmosh. ' + keep.format(who=f'LEmosh, exactly as in {A} and {B}')
    else:
        m = mosh_plain().replace('in image 1 and image 2', f'in {B}')
        head = (hollis_block() + f'. {A[0].upper() + A[1:]} shows LEhollis. ' + m + ' He is LEmosh. '
                + keep.format(who=f'both characters, LEhollis exactly as in {A} and LEmosh exactly as in {B}'))
    return ' '.join(x for x in (head, staging, extra, TAIL) if x)


def graph(kf, seed, extra='', order='plate-first', draft=False):
    leads, plate, views, staging = KF[kf]
    unet, clip = (('qwen_image_edit_2511_fp8mixed.safetensors', 'qwen_2.5_vl_7b_fp8_scaled.safetensors') if draft else
                  ('qwen_image_edit_2511_bf16.safetensors', 'qwen_2.5_vl_7b.safetensors'))   # model_lineup draft / final
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': unet, 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': clip, 'type': 'qwen_image', 'device': 'default'}},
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
        '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': prompt(kf, extra, order)}},
        '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'prompt': negative(leads)}},
        '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
        '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay79_kf{"_draft" if draft else ""}/{FOLDER[tuple(leads)]}_{kf}/{kf}' + ('_x' if extra else '') + ('_p' if order == 'plate-first' else '') + f'_s{seed}'}}})
    if len(leads) == 1:
        refs = [FRONT[leads[0]], view_ref(leads[0], views[leads[0]]), plate_ref(plate)]
    else:
        refs = [FRONT['hollis'], FRONT['mosh'], plate_ref(plate)]
    if order == 'plate-first':
        refs = refs[2:] + refs[:2]
    for i, r in enumerate(refs, 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]
    return g


def check_ctrl():
    p = os.path.join(INPUT, *FRONT['mosh'].split('/'))
    got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if got != CTRL_A_SHA:
        raise SystemExit(f'{p}: sha256 {got} is not the registered control A')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190); ap.add_argument('--kf', required=True)
    ap.add_argument('--seeds', type=int, default=4); ap.add_argument('--seed-offset', type=int, default=0)
    ap.add_argument('--extra', default='', help='staging text appended (never a character re-description)')
    ap.add_argument('--order', default='plate-first', choices=['plate-first', 'refs-first'])
    ap.add_argument('--draft', action='store_true', help='model_lineup draft (fp8mixed + fp8 text encoder) for staging tests; never a final')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    check_ctrl()
    kfs = a.kf.split(',')
    jobs = [(k, 800000 + 1000 * list(KF).index(k) + a.seed_offset + i) for k in kfs for i in range(a.seeds)]
    for n, (k, seed) in enumerate(jobs):
        g = graph(k, seed, a.extra, a.order, a.draft)
        p = os.path.join(WF_DIR, f'{k}__{seed}{"_x" if a.extra else ""}{"_p" if a.order == "plate-first" else ""}{"_d" if a.draft else ""}.json')
        json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', k, seed, flush=True)
        if a.dry:
            print(g['10']['inputs']['prompt']); continue
        leads = KF[k][0]
        subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay79_kf', '--job', k,
                        '--model', ('edit2511_fp8mixed_DRAFT+' if a.draft else 'edit2511_bf16_split+') + a.order + '+' + '+'.join(f'{l}_{LORA[l][0].split("_")[-1][:-12]}@{LORA[l][1]:g}' for l in leads),
                        '--outdir', rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 keyframe {k} seed={seed} order={a.order}' + (' DRAFT' if a.draft else '')] +
                       (['--keep'] if n < len(jobs) - 1 else []))
