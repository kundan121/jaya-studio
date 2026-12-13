r"""JAY-9: pi-H3 1.5 (Lakonik/pi-H3) on MiniMax H3 FL2VA, EVALUATION ONLY (owner card ccb85deb, 9 Dec 2026).
MiniMax H3 licence: outputs are never published, shown publicly, put in a Script Package or used to train anything (V.3/V.4).
usage: python.exe -I pih3_tests_eval.py --port 8194 [--model pih3|flash_i2v] [--tests v1_i2v_hollis,v3_two_chars] [--seeds 620201,620202,620203] [--steps 4] [--dry]
Graph = the vendor's pi-H3-1_5-DWD workflow (ComfyUI-piFlow f259c78) flattened to API form, with these changes:
 - sparse attention node (BlockSparseAttention, INT8 Sol) removed = dense attention, best quality per the vendor;
 - text encoder qwen3vl int8_convrot (the nvfp4 one needs Blackwell); video VAE fp16 (only encodes the first frame);
 - first frame = the same round-2 keyframe LTX-2.5 started from, scaled to 1344x768 (centre crop); 124 frames = 5.17 s at 24 fps.
Schedule as the workflow: MiniMaxH3SigmaShift 12/3, pi-Flow Scheduler steps N, min_raw_t 0, max_raw_t 1.0, final_step_size_scale 0.5,
euler, BasicGuider (no CFG), DWD Decode for pixels, VAEDecodeAudio for sound (saved in the mp4).
Prompts: the same action text LTX-2.5 got in round 2 (video_tests_r2.py), in the official MiniMax H3 prompt layout."""
import argparse, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'C:\work\studio_media_r2\eval_h3\wf'
OUTDIR = r'C:\work\studio_media_r2\eval_h3\output'
UNET = 'minimax_h3_fl2va_pruned_int8_convrot.safetensors'
ADAPTER = {2: 'pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors', 4: 'pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors'}
TE = 'qwen3vl_32b_minimax_h3_int8_convrot.safetensors'
VAE = 'minimax_h3_video_vae_fp16.safetensors'
AVAE = 'minimax_h3_audio_vae_fp32.safetensors'
FLASH_FL2VA = 'minimax_h3_fl2va_hyperflow_flash_14b-int8_convrot.safetensors'
W, H, LEN = 1344, 768, 124
KF = {'v1_i2v_hollis': 'jay62/kf_hollis_start.png', 'v3_two_chars': 'jay62/kf_both_start.png'}

_src = open(os.path.join(HERE, 'video_tests_r2.py'), encoding='utf-8').read().split('def ltx_common')[0]
_ns = {'__file__': os.path.join(HERE, 'video_tests_r2.py'), '__name__': 'r2_prompts'}
exec(compile(_src, 'video_tests_r2.py', 'exec'), _ns)
R2 = _ns['PROMPTS']  # the LTX-2.5 round-2 prompts (end with the quiet-room-tone sentence)
SIL = _ns['SIL']


def prompt(tid):
    body = R2[tid].replace(SIL, '').strip()
    return ('integrated_multimodal_description: [Shot 1] Painterly 2D feature-animation cartoon, static camera, no cuts. ' + body +
            ' No one speaks.\n\noverall_soundscape: Quiet indoor room tone, soft paper rustle and small footstep and cloth sounds that '
            'match the action.\n\nnon_diegetic_music: None.')


def graph(tid, seed, steps):
    g = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': UNET, 'weight_dtype': 'default'}},
         '2': {'class_type': 'Load LakonLab Adapter', 'inputs': {'model': ['1', 0], 'adapter_name': ADAPTER[steps], 'adapter_strength': 1.0}},
         '19': {'class_type': 'MiniMaxH3SigmaShift', 'inputs': {'model': ['2', 0], 'shift_video': 12.0, 'shift_audio': 3.0}},
         '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TE, 'type': 'minimax', 'device': 'default'}},
         '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': VAE}},
         '5': {'class_type': 'VAELoader', 'inputs': {'vae_name': AVAE}},
         '21': {'class_type': 'LoadImage', 'inputs': {'image': KF[tid]}},
         '23': {'class_type': 'ImageScale', 'inputs': {'image': ['21', 0], 'upscale_method': 'lanczos', 'width': W, 'height': H, 'crop': 'center'}},
         '6': {'class_type': 'MiniMaxH3ImageToVideo', 'inputs': {'clip': ['3', 0], 'vae': ['4', 0], 'prompt': prompt(tid), 'width': W,
                                                                'height': H, 'length': LEN, 'first_frame': ['23', 0]}},
         '7': {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}},
         '8': {'class_type': 'pi-Flow Scheduler', 'inputs': {'model': ['19', 0], 'steps': steps, 'min_raw_t': 0.0, 'max_raw_t': 1.0,
                                                            'final_step_size_scale': 0.5}},
         '9': {'class_type': 'BasicGuider', 'inputs': {'model': ['19', 0], 'conditioning': ['6', 0]}},
         '10': {'class_type': 'RandomNoise', 'inputs': {'noise_seed': seed}},
         '11': {'class_type': 'SamplerCustomAdvanced', 'inputs': {'noise': ['10', 0], 'guider': ['9', 0], 'sampler': ['7', 0],
                                                                  'sigmas': ['8', 0], 'latent_image': ['6', 1]}},
         '12': {'class_type': 'DWD Decode', 'inputs': {'samples': ['11', 0]}},
         '13': {'class_type': 'VAEDecodeAudio', 'inputs': {'samples': ['11', 0], 'vae': ['5', 0]}},
         '14': {'class_type': 'CreateVideo', 'inputs': {'images': ['12', 0], 'audio': ['13', 0], 'fps': 24.0}},
         '15': {'class_type': 'SaveVideo', 'inputs': {'video': ['14', 0], 'format': 'auto', 'codec': 'auto',
                                                      'filename_prefix': f'EVAL_PIH3/{tid}/EVAL_PIH3_{tid}_{steps}step_s{seed}'}}}
    return g


def graph_flash(tid, seed):
    """Vendor template hyperflow_i2v_int8_api.json (ComfyUI-HyperFlow-Flash 356649c): FL2VA Flash int8, HyperFlowSigmas 6, VAE decode."""
    g = graph(tid, seed, 4)
    for k in ('2', '19', '8', '12'):
        g.pop(k)
    g['1'] = {'class_type': 'HyperFlowLoader', 'inputs': {'unet_name': FLASH_FL2VA}}
    g['8'] = {'class_type': 'HyperFlowSigmas', 'inputs': {'model': ['1', 0], 'steps': 6}}
    g['9']['inputs']['model'] = ['1', 0]
    g['12'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['11', 0], 'vae': ['4', 0]}}
    g['15']['inputs']['filename_prefix'] = f'EVAL_H3/{tid}/EVAL_H3_{tid}_flash_fl2va_int8_s{seed}'
    return g


ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8194); ap.add_argument('--tests', default='v1_i2v_hollis,v3_two_chars')
ap.add_argument('--seeds', default='620201,620202,620203'); ap.add_argument('--steps', type=int, default=4, choices=[2, 4])
ap.add_argument('--model', default='pih3', choices=['pih3', 'flash_i2v']); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
os.makedirs(WF_DIR, exist_ok=True)
for tid in a.tests.split(','):
    for seed in map(int, a.seeds.split(',')):
        if a.model == 'flash_i2v':
            g, tag, mname = graph_flash(tid, seed), 'flash_fl2va_int8', 'EVAL_H3_hyperflow_flash_fl2va_int8'
        else:
            g, tag, mname = graph(tid, seed, a.steps), f'{a.steps}step', f'EVAL_PIH3_{a.steps}step'
        p = os.path.join(WF_DIR, f'EVAL_{a.model}_{tid}__{tag}__{seed}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
        print('RUN', tid, seed, p, flush=True)
        if not a.dry:
            subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--outdir', OUTDIR, '--tag', 'video_pih3_eval',
                            '--job', tid, '--model', mname, '--note', f'seed={seed}'])
