"""JAY-62: frame interpolation check, RIFE 4.26 vs 4.25 (native ComfyUI FrameInterpolate), 16 -> 32 fps on the v1 fp8 take.
usage: python.exe -I interp_test.py [--port 8190]"""
import argparse, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
WF_DIR = r'D:\studio_media\tmp\jay62_wf'
ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8190); ap.add_argument('--src', default='jay62/pose_v1_hollis.mp4')
a = ap.parse_args(); os.makedirs(WF_DIR, exist_ok=True)
for m in ('rife_v4.26.safetensors', 'rife_v4.25.safetensors'):
    g = {
     '1': {'class_type': 'LoadVideo', 'inputs': {'file': a.src}},
     '2': {'class_type': 'GetVideoComponents', 'inputs': {'video': ['1', 0]}},
     '3': {'class_type': 'FrameInterpolationModelLoader', 'inputs': {'model_name': m}},
     '4': {'class_type': 'FrameInterpolate', 'inputs': {'interp_model': ['3', 0], 'images': ['2', 0], 'multiplier': 2}},
     '5': {'class_type': 'CreateVideo', 'inputs': {'images': ['4', 0], 'fps': 32.0}},
     '9': {'class_type': 'SaveVideo', 'inputs': {'video': ['5', 0], 'filename_prefix': f'jay62/i1_interp/{m[:-12]}_s0', 'format': 'auto', 'codec': 'auto'}},
    }
    p = os.path.join(WF_DIR, f'i1_interp__{m[:-12]}.json'); json.dump(g, open(p, 'w', encoding='utf-8'), indent=1)
    subprocess.run([PY, '-I', os.path.join(HERE, 'take.py'), p, '--port', str(a.port), '--tag', 'interp_r1', '--job', 'i1_interp',
                    '--model', m[:-12], '--note', f'src={a.src} x2 16->32fps'])
