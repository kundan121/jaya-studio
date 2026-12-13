r"""JAY-79: state plates for E05 (shot list JAY-77 rev 1, section 6, plate rule 2): edits of a locked plate, props only, never
a character. Qwen-Image-Edit-2511 bf16 (keyframe "final" set-up, no LoRA), 40 steps, CFG 4, shift 3.1, CFGNorm, the parent
plate's native reference as image 1, output at the same size. Each take is compared with its parent by diff_overlay() (the
changed-pixel map in red on the parent): nothing outside the intended prop may move.
Parents are locked plates (plates.json); a state plate made from another state plate names that one as parent.
usage: python.exe -I e05_state_plates.py --states HALL-1b,BATH-1b [--seeds 2] [--seed-offset 0] [--dry]
       python.exe -I e05_state_plates.py --overlay <take.png> --parent HALL-1     (writes <take>_diff.png, prints changed share)
Output: D:\studio_media\output\mr8190\jay79_states\<state>_s<seed>_00001_.png ; takes logged by take.py (tag jay79_states).
"""
import argparse, hashlib, json, os, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
INPUT = r'D:\studio_media\comfyui\input'
SETS = r'D:\studio_media\sets'
WF_DIR = r'D:\studio_media\tmp\jay79_states_wf'
KEEP = ' Keep everything else in image 1 exactly as it is: the same camera, framing, perspective, walls, floor, light, colours and painted style. No people, no characters, no animals, no text.'
NEG = 'people, person, character, animal, cat, raccoon, text, letters, numbers, logo, watermark, changed camera angle, different room, 3D render, photo, blurry'

# state: (parent plate, edit instruction)
STATES = {
    'HALL-1b': ('HALL-1', 'Close the bathroom door at the far end of the hallway: the white door is now shut flat in its frame, so the bathroom is no longer visible.'),
    'HALL-1c': ('HALL-1b', 'The hall runner rug is now rucked up: about halfway down the hallway it is pushed into one crooked diagonal fold, a raised ridge of rug whose pointed end aims at the closed bathroom door at the far end. The rest of the runner still lies flat.'),
    'HALL-1d': ('HALL-1', 'The bathroom door at the far end of the hallway is now almost closed, open only a narrow crack about a hand wide, with a thin strip of bright bathroom light showing in the gap.'),
    'HALL-2b': ('HALL-2', 'The bathroom door is now closed: its plain white inside face fills the whole doorway, with a round brass handle at hip height and a small brass turn lock just above it. The hallway beyond is no longer visible.'),
    'HALL-3b': ('HALL-3', 'The hall runner rug in the foreground is now rucked up into one crooked diagonal fold, a raised ridge of rug whose pointed end aims at the bathroom door.'),
    'HALL-3c': ('HALL-3b', 'The bathroom door is now open a narrow crack about a hand wide, a thin vertical strip of bright bathroom light in the gap.'),
    'HALL-3d': ('HALL-3', 'The bathroom door is now open a narrow crack about a hand wide, a thin vertical strip of bright bathroom light in the gap.'),
    'BATH-1b': ('BATH-1', 'Turn the round shower dial on the right wall: its pointer now points exactly at the small painted red dot.'),
    'BATH-1c': ('BATH-1b', 'Close the bathroom door at the back left: the white door is now shut flat in its frame, the hallway no longer visible.'),
    'BATH-1d': ('BATH-1c', 'Turn the round shower dial on the right wall further, past the red dot, as far as it goes: its pointer now points to the end stop of the dial.'),
    'KIT-1b': ('KIT-1', 'The lever of the single-lever mixer tap is now turned to the hot side.'),
    'KIT-2b': ('KIT-2-close@v2', 'Add one small damp paw print, a faint darker smudge with four toe pads, on the fridge door just below the white board.'),
}
# Pre-lock cleanup of a picked master candidate (set only, never a character): parent is the raw take file.
# HALL-1: Qwen-Image-2512 drew four bedroom doors in 4/4 seeds; the geography (shot list 2) has two, near the bathroom end.
# HALL-2: the bathroom door leaf shows swung into the hall; for S12 it closes toward the camera, so it opens into the bathroom.
STATES.update({
    'HALL-1-clean': (r'D:\studio_media\output\mr8190\jay79_plates\HALL-1_s790103_00001_.png', 'Remove the two doors nearest the camera, one in the left wall and one in the right wall, together with their casings and handles: in their place the side walls are plain, blank scuffed cream wall with white skirting boards. Keep the two doors further down the hallway near the bathroom, the open bathroom door at the far end, the runner, the ceiling light and everything else exactly as they are.'),
    'HALL-2-clean': (r'D:\studio_media\output\mr8190\jay79_plates\HALL-2_s790204_00001_.png', 'Remove the open white door leaf standing just inside the left jamb of the doorway, with its hinges: in its place the hallway wall continues, plain cream wall with a white skirting board, and the closed bedroom door further down the left wall stays. Keep the doorway casing, the runner, the bedroom doors, the living room at the far end and everything else exactly as they are.'),
})
SEED0 = 791001


def ref(plate):
    lock = json.load(open(os.path.join(SETS, 'plates.json'), encoding='utf-8'))[plate]
    src = lock['ref_path']
    got = hashlib.sha256(open(src, 'rb').read()).hexdigest()
    if got != lock['ref_sha256']:
        raise SystemExit(f'{src}: sha256 {got} does not match the lock')
    dst = os.path.join(INPUT, 'jay79', os.path.basename(src))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return 'jay79/' + os.path.basename(src), lock['ref_size']


def stage_file(path):
    from PIL import Image
    dst = os.path.join(INPUT, 'jay79', 'clean', os.path.basename(path)); os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(path, dst)
    return 'jay79/clean/' + os.path.basename(path), Image.open(path).size


def graph(state, seed):
    parent, text = STATES[state]
    img, (w, h) = stage_file(parent) if os.path.isfile(parent) else ref(parent)
    return {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_bf16.safetensors', 'weight_dtype': 'default'}},
            '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
            '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
            '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
            '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
            '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
            '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
            '30': {'class_type': 'LoadImage', 'inputs': {'image': img}},
            '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'image1': ['30', 0], 'prompt': 'Edit image 1. ' + text + KEEP}},
            '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['21', 0], 'vae': ['22', 0], 'image1': ['30', 0], 'prompt': NEG}},
            '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
            '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
            '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': w, 'height': h, 'batch_size': 1}},
            '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
                  'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
            '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
            '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'jay79_states/{state}_s{seed}'}}}


def diff_overlay(take, parent):
    import numpy as np
    from PIL import Image
    src = parent if os.path.isfile(parent) else json.load(open(os.path.join(SETS, 'plates.json'), encoding='utf-8'))[parent]['ref_path']
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.int16)
    b_im = Image.open(take).convert('RGB').resize((a.shape[1], a.shape[0]), Image.LANCZOS)
    b = np.asarray(b_im).astype(np.int16)
    d = np.abs(a - b).max(axis=2)
    mask = d > 40
    over = a.copy().astype(np.uint8)
    over[mask] = (0.35 * over[mask] + 0.65 * np.array([255, 0, 0])).astype(np.uint8)
    side = np.concatenate([a.astype(np.uint8), np.asarray(b_im), over], axis=1)
    out = take[:-4] + '_diff.png'
    Image.fromarray(side).resize((side.shape[1] // 2, side.shape[0] // 2), Image.LANCZOS).save(out)
    return out, float(mask.mean()), float(d.mean())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190); ap.add_argument('--states', default='')
    ap.add_argument('--seeds', type=int, default=2); ap.add_argument('--seed-offset', type=int, default=0)
    ap.add_argument('--overlay', default=''); ap.add_argument('--parent', default='')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.overlay:
        out, share, mean = diff_overlay(a.overlay, a.parent or STATES[os.path.basename(a.overlay).split('_s')[0]][0])
        print(json.dumps({'take': a.overlay, 'diff': out, 'changed_share_dE40': round(share, 4), 'mean_abs_diff': round(mean, 2)}))
        raise SystemExit
    os.makedirs(WF_DIR, exist_ok=True)
    jobs = [(s, SEED0 + 100 * list(STATES).index(s) + a.seed_offset + i) for s in a.states.split(',') for i in range(a.seeds)]
    for n, (s, seed) in enumerate(jobs):
        g = graph(s, seed); p = os.path.join(WF_DIR, f'{s}__{seed}.json')
        json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', s, seed, flush=True)
        if a.dry: continue
        subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay79_states', '--job', s, '--model', 'edit2511_bf16_split',
                        '--outdir', rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 state plate {s} (parent {STATES[s][0]}) seed={seed}']
                       + (['--keep'] if n < len(jobs) - 1 else []))
