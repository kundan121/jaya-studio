r"""JAY-9 (11 Dec 2026): a new two-character opening keyframe for the v3 video test, made with both picked character LoRAs.

Why: the old keyframe jay62/kf_both_start.png (8 Dec, before the LoRAs) fails Continuity QA item M-O2a (Mosh's sleeves reach the
wrist), and every video model copies that, so no v3 frame could pass. This edits that keyframe: same hallway, framing and poses;
both characters redrawn from their v1.0 plain front views, with the Bible line "sleeves pushed up to the forearms".
Set-up: Qwen-Image-Edit-2511 fp8mixed, text encoder on CPU (as ckpt_test.py), LoRAs Hollis ws2-000012 @0.8 and Mosh final (ws2) @1.0
(asset_register lora:*:edit2511), 40 steps, CFG 4.0, shift 3.1, CFGNorm, euler/simple, 1664x928 like the original.
Image 1 = Hollis front, image 2 = Mosh front, image 3 = old keyframe. Negatives of both Bibles joined.
usage: python.exe -I kf_two_chars.py [--port 8196] [--seeds 700301,700302,700303,700304] [--mosh-ctrl A|grey|B] [--dry]
Since 13 Dec 2026 (JAY-168) Mosh's image 2 is the production control A by default (see MOSH_CTRL_DEFAULT).
Keyframe review (Art Director faa5362a): render 4 seeds, full QA incl. H-M4b, then keyframe_packet.py for 4x edge crops.
Outputs D:\studio_media\output\jay9_ckpt\kf_two\kf_s<seed>_00001_.png ; every take logged by take.py (tag jay9_kf)."""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves the script folder off sys.path
from ckpt_test import PY, TAKE, INPUT, WF_DIR, negative, stage_controls

OLD_KF = 'jay62/kf_both_start.png'
TEXT = ('Image 1 shows the character LEhollis. Image 2 shows the character LEmosh. Edit image 3: keep the hallway, the lighting, the camera '
        'framing and both poses exactly as they are. Redraw the cat woman on the left as LEhollis, exactly as in image 1, holding the rent '
        'notice. Redraw the raccoon on the right as LEmosh, exactly as in image 2: oversized plain muted-mustard hoodie with the hood down, '
        'drawstrings, a front pocket and sleeves pushed up to the forearms so warm-grey forearm fur shows between the sleeve and the '
        'dark-brown paw, no trousers, bare dark-brown paw feet. Painterly 2D feature-animation style.')
# --no-old (11 Dec): every keyframe made from OLD_KF copies its too-narrow Mosh (hoodie width / figure ~0.50 against 0.62 on his
# front master; check 4 body width -20 %, JAY-9 comment f72bc012). This variant drops OLD_KF and describes the same hallway in text.
TEXT_NO_OLD = ('Image 1 shows the character LEhollis. Image 2 shows the character LEmosh. A wide shot in a narrow, warmly lit apartment '
        'hallway with cream walls, white doors and a wooden floor, camera at chest height, both characters seen full-length from the ear '
        'tips to the feet, standing side by side and facing the viewer. On the left, LEhollis exactly as in image 1, holding a printed '
        'rent notice up in one hand. On the right, LEmosh exactly as in image 2, with exactly the same stocky, wide, round build and body '
        'proportions as in image 2, standing on both feet with both arms hanging down at his sides: oversized plain muted-mustard hoodie '
        'with the hood down, drawstrings, a front pocket and sleeves pushed up to the forearms so warm-grey forearm fur shows between the '
        'sleeve and the dark-brown paw, no trousers, bare dark-brown paw feet. Painterly 2D feature-animation style.')


MOSH_LORA = 'LEmosh_edit2511_ws2.safetensors'   # production (asset_register lora:mosh:edit2511)
# Production Mosh front control (JAY-168, Art Director faa5362a, 13 Dec 2026): the Bible front view re-cut with the v2c
# de-fringe onto flat #6E7881 (asset_register control:mosh:turn_front_ctrlA). It cut the light rim around Mosh by more than
# half on every test seed. '--mosh-ctrl grey' gives the old grey Bible sheet, for comparison only; B is a test file.
MOSH_CTRL_DEFAULT = 'A'
CTRL_SHA = {'A': 'daf3192c24047328e99112e4318fdeabecf94f9522a75e9d04ca55e3b76e80f0'}


def check_ctrl(mosh_ctrl):
    """Refuse to render if the production control's ComfyUI copy differs from the registered file."""
    if mosh_ctrl not in CTRL_SHA:
        return
    import hashlib
    p = os.path.join(INPUT, 'jay9ckpt', f'mosh_ctrl{mosh_ctrl}', 'turn_front.png')
    got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if got != CTRL_SHA[mosh_ctrl]:
        raise SystemExit(f'{p}: sha256 {got} is not the registered control {mosh_ctrl} ({CTRL_SHA[mosh_ctrl]})')


def graph(seed, hs=0.8, extra='', no_old=False, ms=1.0, mosh_lora=MOSH_LORA, mtag='', mosh_ctrl=''):
    neg = negative('hollis') + ', ' + negative('mosh')
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_edit_2511_fp8mixed.safetensors', 'weight_dtype': 'default'}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b_fp8_scaled.safetensors', 'type': 'qwen_image', 'device': 'cpu'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
         '6': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'LEhollis_edit2511_ws2-000012.safetensors', 'strength_model': hs}},
         '14': {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['6', 0], 'lora_name': mosh_lora, 'strength_model': ms}},
         '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['14', 0], 'shift': 3.1}},
         '5': {'class_type': 'CFGNorm', 'inputs': {'model': ['4', 0], 'strength': 1.0}},
         '10': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': (TEXT_NO_OLD if no_old else TEXT) + (' ' + extra if extra else '')}},
         '11': {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': neg}},
         '12': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['10', 0], 'reference_latents_method': 'index_timestep_zero'}},
         '13': {'class_type': 'FluxKontextMultiReferenceLatentMethod', 'inputs': {'conditioning': ['11', 0], 'reference_latents_method': 'index_timestep_zero'}},
         '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 1664, 'height': 928, 'batch_size': 1}},
         '8': {'class_type': 'KSampler', 'inputs': {'model': ['5', 0], 'seed': seed, 'steps': 40, 'cfg': 4.0, 'sampler_name': 'euler',
               'scheduler': 'simple', 'positive': ['12', 0], 'negative': ['13', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
         '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
         '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': f'kf_two/kf_s{seed}' + (f'_h{hs:g}' if hs != 0.8 else '') + ('_x' if extra else '') + ('_n' if no_old else '') + (f'_m{ms:g}' if ms != 1.0 else '') + (f'_{mtag}' if mtag else '') + (f'_c{mosh_ctrl}' if mosh_ctrl else '')}}}
    # --mosh-ctrl A|B (JAY-168 fcc126fa): Mosh's front control re-cut on a flat tone (make_controls_kf.py) instead of the grey sheet
    mref = f'jay9ckpt/mosh_ctrl{mosh_ctrl}/turn_front.png' if mosh_ctrl else stage_controls('mosh')[0]
    refs = [stage_controls('hollis')[0], mref] + ([] if no_old else [OLD_KF])   # front plain views (+ old keyframe)
    for i, r in enumerate(refs, 1):
        g[f'30{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        g['10']['inputs'][f'image{i}'] = [f'30{i}', 0]
    return g


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8196)
    ap.add_argument('--seeds', default='700301,700302,700303,700304'); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--hs', type=float, default=0.8, help='Hollis LoRA strength'); ap.add_argument('--extra', default='', help='text appended to the prompt')
    ap.add_argument('--ms', type=float, default=1.0, help='Mosh LoRA strength (JAY-168 halo test)')
    ap.add_argument('--no-old', action='store_true', help='no old keyframe as image 3; hallway described in text (narrow-Mosh fix)')
    ap.add_argument('--mosh-lora', default=MOSH_LORA, help='Mosh LoRA file (JAY-168 de-fringed retrain test)')
    ap.add_argument('--mtag', default='', help='file-name tag for a non-production Mosh LoRA, e.g. v2c')
    ap.add_argument('--mosh-ctrl', default=MOSH_CTRL_DEFAULT, choices=['A', 'B', 'grey'],
                    help='Mosh front control: A = production (flat #6E7881, default); grey = old Bible sheet (comparison); B = test')
    a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
    if a.mosh_ctrl == 'grey':
        a.mosh_ctrl = ''   # '' = grey sheet inside graph(); file names stay as before (no _c tag)
    check_ctrl(a.mosh_ctrl)
    for seed in map(int, a.seeds.split(',')):
        p = os.path.join(WF_DIR, f'kf_two__{seed}_h{a.hs:g}{"_x" if a.extra else ""}{"_n" if a.no_old else ""}{f"_m{a.ms:g}" if a.ms != 1.0 else ""}{f"_{a.mtag}" if a.mtag else ""}{f"_c{a.mosh_ctrl}" if a.mosh_ctrl else ""}.json')
        json.dump(graph(seed, a.hs, a.extra, a.no_old, a.ms, a.mosh_lora, a.mtag, a.mosh_ctrl), open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN kf_two', seed, flush=True)
        if not a.dry:
            subprocess.run([PY, '-I', TAKE, p, '--port', str(a.port), '--outdir', r'D:\studio_media\output\jay9_ckpt', '--tag', 'jay9_kf', '--job', 'kf_two',
                            '--model', f'edit2511_fp8mixed+hollis_ws2-000012@{a.hs:g}+mosh_{a.mtag or "final"}@{a.ms:g}' + ('+x' if a.extra else '') + ('+noold' if a.no_old else '') + (f'+ctrl{a.mosh_ctrl}' if a.mosh_ctrl else ''), '--keep',
                            '--note', f'JAY-9 two-character keyframe; seed={seed}; {TEXT_NO_OLD if a.no_old else TEXT} {a.extra}'])
