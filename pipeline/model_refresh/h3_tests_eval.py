r"""JAY-107: MiniMax H3 Ref2VA, EVALUATION ONLY (owner, JAY-2 card 34236c3e; route card a29f065f "flash_node", 9 Dec 2026).
H3 stays excluded for production (plan 5.2): outputs are never published, shown publicly, put in a Script Package or used to train anything.
usage: python.exe -I h3_tests_eval.py --port 8194 [--tests v3_two_chars,v1_i2v_hollis] [--seeds 620201,620202,620203] [--dry]
Graph = the vendor's hyperflow_ref2v_int8 template (ComfyUI-HyperFlow-Flash 356649c): HyperFlowLoader (INT8 convrot ref2va Flash 14B),
native CLIPLoader type minimax (Qwen3-VL-32B int8_convrot), native MiniMaxH3ReferenceToVideo (1344x768, 124 frames = 5.17 s at 24 fps,
ref_image_size match), HyperFlowSigmas 6 steps, euler, BasicGuider (no CFG). Audio is not decoded (Channel A is near-silent).
References: the round-2 keyframe of the shot (Picture 1) + the four approved v1.0 turnaround masters of each character in the shot
(asset_register.csv, state approved). Prompts: canonical Bible blocks copied exactly, written the way the MiniMax guide asks
(subject, action, setting, camera, sound in one prompt; inputs named <Picture i>; no negative prompt)."""
import argparse, json, os, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
INPUT = r'D:\studio_media\comfyui\input'
WF_DIR = r'C:\work\studio_media_r2\eval_h3\wf'
OUTDIR = r'C:\work\studio_media_r2\eval_h3\output'
UNET = 'minimax_h3_ref2va_hyperflow_flash_14b-int8_convrot.safetensors'
TE = 'qwen3vl_32b_minimax_h3_int8_convrot.safetensors'
VAE = 'minimax_h3_video_vae_fp16.safetensors'
W, H, LEN = 1344, 768, 124
CH = r'D:\youtube_channel\characters'
MASTERS = {  # asset_register.csv rows <lead>:sheet:turn_* (v1.0, approved)
 'hollis': [rf'{CH}\hollis\sheets\hollis_turn_front__v2_s89796454.png', rf'{CH}\hollis\sheets\hollis_turn_34__v2_s430266070.png',
            rf'{CH}\hollis\sheets\hollis_turn_side__v2_s215823790.png', rf'{CH}\hollis\sheets\hollis_turn_back__v2_s89354299.png'],
 'mosh': [rf'{CH}\mosh\sheets\mosh_turn_front__v2_s961242221.png', rf'{CH}\mosh\sheets\mosh_turn_34__v2_s1762292089.png',
          rf'{CH}\mosh\sheets\mosh_turn_side__v2_s279218473.png', rf'{CH}\mosh\sheets\mosh_turn_back_s1493057708.png']}
KF = {'v1_i2v_hollis': 'jay62/kf_hollis_start.png', 'v3_two_chars': 'jay62/kf_both_start.png'}
BLOCK = {  # Bible v1.0 section 7 canonical blocks, copied exactly
 'hollis': ('LEhollis, an anthropomorphic tabby cat woman, 29, tall and slim with an upright posture, warm oatmeal-tan fur with soft brown '
            'tabby markings on the head only: three short stripes in the middle of the forehead, a small spot above each eye, two thin stripes '
            'on each cheek, brown rims on the ears, a few stripes on the nape, large lime-green eyes with a thin black eyeliner wing, tall pointed '
            'ears with blush-pink inner ears, a long slender tail with brown rings and a long dark brown tip, wearing a warm-white collared shirt '
            'under an oversized forest-green open-front cardigan with ribbed cuffs and hem, ink-black trousers, smooth plain tan hands, bare plain '
            'tan feet, painterly 2D feature-animation style, soft lighting'),
 'mosh': ('LEmosh, an anthropomorphic raccoon man, 27, round and chunky with a big belly and a low centre of gravity, warm-grey fur, a symmetrical '
          'black bandit mask outlined in cream, short ears with rounded tips and cream rims, a big bushy tail with three dark brown-black rings and '
          'a dark tip cap, wearing an oversized plain muted-mustard hoodie with the hood down, drawstrings, a front pocket and sleeves pushed up to '
          'the forearms, no trousers, bare dark-brown paw feet, painterly 2D feature-animation style, soft lighting')}
SOUND = ' Sound: quiet room tone only, no dialogue, no music.'
PROMPTS = {
 'v1_i2v_hollis': ('<Picture 1> is the opening frame of the shot. <Picture 2>, <Picture 3>, <Picture 4> and <Picture 5> are the model sheet of the '
                   'cat woman (front, three-quarter, side and back views): ' + BLOCK['hollis'] + '. '
                   'In the room from <Picture 1>, the cat woman tears open the envelope, reads the letter, and her ears flatten in annoyance. '
                   'She keeps the exact design, markings, colours and outfit of her model sheet. Static camera at her eye level, no cuts. '
                   'Painterly 2D feature-animation style, soft lighting.' + SOUND),
 'v3_two_chars': ('<Picture 1> is the opening frame of the shot. <Picture 2>, <Picture 3>, <Picture 4> and <Picture 5> are the model sheet of the '
                  'cat woman (front, three-quarter, side and back views): ' + BLOCK['hollis'] + '. <Picture 6>, <Picture 7>, <Picture 8> and '
                  '<Picture 9> are the model sheet of the raccoon man (front, three-quarter, side and back views): ' + BLOCK['mosh'] + '. '
                  'Static wide shot in the small apartment hallway from <Picture 1>. The cat woman on the left holds up a rent notice and taps it; '
                  'the raccoon man on the right shrugs with an innocent smile and slowly backs away. Both keep their exact designs, markings, colours '
                  'and outfits from their model sheets. Static camera, no cuts. Painterly 2D feature-animation style, soft lighting.' + SOUND)}
CAST = {'v1_i2v_hollis': ['hollis'], 'v3_two_chars': ['hollis', 'mosh']}


def stage_refs(tid):
    """Copies the approved masters into the ComfyUI input folder (copies only; sources untouched). Returns input-relative names."""
    os.makedirs(os.path.join(INPUT, 'eval_h3'), exist_ok=True)
    names = [KF[tid]]
    for lead in CAST[tid]:
        for src in MASTERS[lead]:
            dst = os.path.join(INPUT, 'eval_h3', os.path.basename(src))
            if not os.path.exists(dst):
                shutil.copy2(src, dst)
            names.append('eval_h3/' + os.path.basename(src))
    assert len(names) <= 9
    return names


def graph(tid, seed):
    g = {'1': {'class_type': 'HyperFlowLoader', 'inputs': {'unet_name': UNET}},
         '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TE, 'type': 'minimax', 'device': 'default'}},
         '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': VAE}}}
    r2v = {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': PROMPTS[tid], 'width': W, 'height': H, 'length': LEN, 'ref_image_size': 'match'}
    for i, name in enumerate(stage_refs(tid)):
        g[str(20 + i)] = {'class_type': 'LoadImage', 'inputs': {'image': name}}
        r2v[f'ref_images.ref_image_{i}'] = [str(20 + i), 0]
    g['5'] = {'class_type': 'MiniMaxH3ReferenceToVideo', 'inputs': r2v}
    g['6'] = {'class_type': 'HyperFlowSigmas', 'inputs': {'model': ['1', 0], 'steps': 6}}
    g['7'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}}
    g['8'] = {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed}}
    g['9'] = {'class_type': 'BasicGuider', 'inputs': {'model': ['1', 0], 'conditioning': ['5', 0]}}
    g['10'] = {'class_type': 'SamplerCustomAdvanced', 'inputs': {'noise': ['8', 0], 'guider': ['9', 0], 'sampler': ['7', 0], 'sigmas': ['6', 0], 'latent_image': ['5', 1]}}
    g['11'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['10', 0], 'vae': ['3', 0]}}
    g['13'] = {'class_type': 'CreateVideo', 'inputs': {'images': ['11', 0], 'fps': 24.0}}
    g['14'] = {'class_type': 'SaveVideo', 'inputs': {'video': ['13', 0], 'filename_prefix': f'EVAL_H3/{tid}/EVAL_H3_{tid}_flash_int8_s{seed}',
                                                     'format': 'auto', 'codec': 'auto'}}
    return g


ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8194); ap.add_argument('--tests', default='v3_two_chars,v1_i2v_hollis')
ap.add_argument('--seeds', default='620201,620202,620203'); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
for tid in a.tests.split(','):
    for seed in map(int, a.seeds.split(',')):
        g = graph(tid, seed)
        p = os.path.join(WF_DIR, f'EVAL_H3_{tid}__flash_int8__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', tid, seed, flush=True)
        if not a.dry:
            subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', OUTDIR, '--tag', 'video_h3_eval',
                            '--job', tid, '--model', 'EVAL_H3_hyperflow_flash_int8', '--note', f'seed={seed}'])
