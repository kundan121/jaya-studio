r"""JAY-79 (E05 pilot keyframes): master set plates for A-S1-E05 "The Queue" (shot list JAY-77 rev 1, section 6).

Plate rule (shot list 6): one empty master plate per locked set-up (no characters, no text), Qwen-Image-2512 per
pipeline\model_lineup.json images_prompt_only (fp8 unet, 50 steps, CFG 4), >= 2 seeds (here 4), picked by the Art Director,
kept at 2x the native 9:16 render (upscaled with the register-approved Real-ESRGAN animevideov3 in plate_upscale.py).
World scale and geography: shot list 2 and 3 (H = Hollis's height = 165 cm).
Deviation noted on JAY-79: KIT-2 shows a BLANK scoreboard and a blank renewal form. Story Bible 2.4 rule 5 and 2.5 say the
scoreboard pictograms, tallies and form contents are composited in the edit, never generated.

Server: the dual-GPU ComfyUI on 8190 (model_refresh\start_dual.ps1 -NoSage): diffusion model on card 0, text encoder and
VAE on card 1 (as gen_backgrounds.py). Every take goes through model_refresh\take.py (full workflow, seed, sha256 ->
D:\studio_media\logs\model_refresh\takes.jsonl, tag jay79_plates).
Output: D:\studio_media\output\mr8190\jay79_plates\<plate>_s<seed>_00001_.png
usage: D:\studio_media\envs\comfy\python.exe -I e05_plates.py [--port 8190] [--plates HALL-1,BATH-1] [--seeds 4] [--dry]
"""
import argparse, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAKE = os.path.join(os.path.dirname(HERE), 'model_refresh', 'take.py')
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay79_plates_wf'
W, H = 928, 1664          # Qwen-Image native 9:16
STYLE = ('Painterly 2D feature-animation background painting, hand-painted with soft brush texture and simplified flat colour shapes, like a background from a 2D animated film, not a photo, soft warm interior light, '
         'muted lived-in colours. Empty scene: no people, no characters, no animals, no text, no letters, no numbers, no logos.')
NEG = ('people, person, character, figure, animal, cat, raccoon, text, letters, words, numbers, writing, logo, watermark, signature, '
       'poster, framed picture, picture on the wall, painting on the wall, toilet, toilet bowl, 3D render, photo, photorealistic, realistic photograph, blurry, distorted perspective, fisheye')
FLAT = ('scuffed cream walls, white skirting boards, worn honey-coloured wooden floorboards, plain white doors with simple white '
        'casings and round brass handles at hip height, the doors reaching most of the way up to the ceiling')
RUNNER = 'a long plain hall runner rug, muted rust colour with a pale cream border and no pattern, lying perfectly straight and flat'

PLATES = {
    'HALL-1': ('A tall vertical view straight down the length of the narrow inner hallway of an old rented apartment, seen from one end '
               'at chest height, level camera, one-point perspective. The hallway is long and narrow, only a little wider than a door is '
               f'tall, with a plain white ceiling and one simple round ceiling light; {FLAT}. {RUNNER}, running down the middle of the '
               'floor. At the far end, the end wall holds the bathroom door, standing wide open, showing a bright white-tiled bathroom '
               'beyond, only a white-tiled wall and the edge of a pale shower curtain visible through it. In the far third of the '
               'hallway, close to the bathroom door, there is one closed bedroom door in the left wall and one in the right wall, facing '
               'each other. The near two thirds of both side walls are long, blank cream walls with no doors, no openings and nothing '
               'hanging on them. Nothing else in the hallway.', ''),
    'HALL-2': ('A tall vertical view from inside a small bathroom, looking out through its open doorway into the apartment hallway, camera '
               'at chest height, level. The white wooden casing of the bathroom doorway frames the whole shot: its left and right jambs '
               'run up the left and right edges of the frame and its head crosses the top. The door leaf itself is out of sight. A strip '
               'of small white floor tiles and a worn wooden threshold along the bottom of the frame. Through the doorway, a narrow, '
               f'brightly lit hallway with {FLAT}; {RUNNER}, running straight away from the doorway down the hall. Just beyond the '
               'doorway, exactly two closed bedroom doors face each other across the hallway, one in each side wall, and no other doors. The far end of the hallway '
               'opens into the living room, only a soft out-of-focus glimpse of a cream wall and part of a window. No pictures, posters '
               'or frames on any wall. The runner is long and reaches from just beyond the threshold all the way down the hallway. Soft '
               'light from behind the camera.', ''),
    'HALL-3': ('A tall vertical floor-level view, the camera lens only a few centimetres above the floorboards of the hallway of an old '
               'rented apartment, so the floor fills the lower half of the frame in steep perspective, looking straight at the closed '
               'white bathroom door at the end of the hall. Under the door there is a clear gap about a hand high, glowing with bright '
               'light from inside the bathroom that spills onto the floorboards. A long, narrow plain hall runner rug, muted rust with a '
               'pale cream border and no pattern, runs from right under the camera straight to the door, lying flat on the worn honey '
               'wooden floorboards, seen from very low. Scuffed cream walls and white skirting boards at the sides. Shallow depth of '
               'field, the near rug sharp, the door slightly soft.', ''),
    'BATH-1': ('A tall vertical view across a small old bathroom, seen from just above the washbasin at chest height, looking toward the '
               'door wall. The front edge of a small plain white shelf runs along the very bottom of the frame. On the far wall, on the '
               'left, the bathroom door stands wide open onto a bright cream hallway. On the right, against the far wall, a walk-in shower '
               'corner with a low white shower tray, a chrome hand shower resting in a wall bracket at head height and a plain pale shower '
               'curtain pushed aside; no bathtub. The right side wall runs from the shower toward the camera: on it an old exposed copper '
               'hot-water pipe runs up from the floor with one visible joint, and at waist height a round chrome shower dial with a single '
               'pointer pointing straight up, a small painted red dot on one side of it and a small painted blue dot on the other side. '
               'Small plain white square tiles up to shoulder height, pale butter-cream painted wall above, pale grey tile floor. Warm soft '
               'light. There is no mirror in the picture. Nothing else in the room.', ', bathtub, reflection, mirror frame, towel with pattern'),
    'KIT-1': ('A tall vertical view, slightly low and from the side, over the kitchen sink of a small old rented apartment. A counter run '
              'along the wall with a deep white ceramic sink and a single-lever chrome mixer tap, its lever turned to the cold side. Under '
              'the sink there are no cupboard doors: an open shelf shows the exposed copper hot-water pipe and drain with one visible '
              'joint. At the left edge of the frame, the edge of an old cream refrigerator door, with a plain sheet of paper held by a '
              'round magnet; the paper has only faint blank lines and an empty signature line. Worn pale wood countertop, a plain white '
              'tiled backsplash, a small window above the sink. Warm afternoon light. The sink is empty.', ', dishes, plates, cups'),
    'KIT-2': ('A tall vertical extreme close-up, straight on, of part of the upper door of an old cream refrigerator: the frame shows '
              'only the flat cream door surface, the board and the paper, which together fill the whole width of the frame; the edges '
              'of the fridge and the rest of the kitchen are out of frame. On the door, '
              'a small plain white dry-erase board divided into three equal columns by two thin drawn lines, otherwise completely blank. '
              'Beside it, held by a round magnet, a plain sheet of paper with only faint blank lines and an empty signature line at the '
              'bottom. Two plain round magnets. Soft warm kitchen light.', ', drawings, doodles, tally marks'),
}
SEED0 = {'HALL-1': 790101, 'HALL-2': 790201, 'HALL-3': 790301, 'BATH-1': 790401, 'KIT-1': 790501, 'KIT-2': 790601}


def wf(text, neg, seed, prefix):
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'qwen_image_2512_fp8_e4m3fn.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_2.5_vl_7b.safetensors', 'type': 'qwen_image', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'qwen_image_vae.safetensors'}},
        '21': {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': ['2', 0], 'device': 'gpu:1'}},
        '22': {'class_type': 'SelectVAEDevice', 'inputs': {'vae': ['3', 0], 'device': 'gpu:1'}},
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': 3.1}},
        '5': {'class_type': 'CLIPTextEncode', 'inputs': {'text': text, 'clip': ['21', 0]}},
        '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': neg, 'clip': ['21', 0]}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': seed, 'steps': 50, 'cfg': 4.0, 'sampler_name': 'euler',
              'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0], 'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['22', 0]}},
        '99': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': prefix}},
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8190)
    ap.add_argument('--plates', default=','.join(PLATES))
    ap.add_argument('--seeds', type=int, default=4)
    ap.add_argument('--seed-offset', type=int, default=0, help='start at SEED0 + offset (more seeds later without repeats)')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    os.makedirs(WF_DIR, exist_ok=True)
    jobs = [(k, SEED0[k] + a.seed_offset + i) for k in a.plates.split(',') for i in range(a.seeds)]
    for n, (k, seed) in enumerate(jobs):
        text, negx = PLATES[k]
        g = wf(text + ' ' + STYLE, NEG + negx, seed, f'jay79_plates/{k}_s{seed}')
        p = os.path.join(WF_DIR, f'{k}__{seed}.json')
        json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', k, seed, flush=True)
        if not a.dry:
            cmd = [PY, '-I', TAKE, p, '--port', str(a.port), '--tag', 'jay79_plates', '--job', k, '--model', 'qwen_image_2512_fp8_split',
                   '--outdir', rf'D:\studio_media\output\mr{a.port}', '--note', f'JAY-79 E05 master plate {k} seed={seed}'] + \
                  (['--keep'] if n < len(jobs) - 1 else [])
            subprocess.run(cmd)
