"""JAY-83: objective upscale checks (job A3). For each upscaled clip, decoded with ffmpeg and area-downscaled back to the source size:
 - fidelity: PSNR (dB) against the source, per frame, mean (higher = adds less that is not in the source; a pure lanczos x4 round trip
   is the ceiling reference);
 - temporal: mean absolute frame-to-frame change (0-255) of the downscaled output divided by the same for the source
   (1.0 = as stable as the source; >1 = added flicker/boiling);
 - detail: mean Laplacian variance of the full-size output relative to a lanczos x4 of the source (how much new high-frequency detail).
usage: python.exe -I upscale_metrics_r2.py --src <src.mp4> name=path [...] [--json out.json]"""
import argparse, json, subprocess
import numpy as np
from PIL import Image
FF = r'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'; FP = r'D:\studio_media\tools\ffmpeg\bin\ffprobe.exe'
ap = argparse.ArgumentParser(); ap.add_argument('--src', required=True); ap.add_argument('items', nargs='+'); ap.add_argument('--json', default='')
a = ap.parse_args()

def size(p):
    o = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout
    return tuple(map(int, o.strip().split(',')[:2]))

def frames(p, w, h, scale_flags='area'):
    raw = subprocess.run([FF, '-v', 'error', '-i', p, '-vf', f'scale={w}:{h}:flags={scale_flags}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32)

def lapvar(p, w, h, n=6, scale=None):
    vf = f'scale={w}:{h}:flags=lanczos' if scale else 'null'
    raw = subprocess.run([FF, '-v', 'error', '-i', p, '-vf', vf, '-frames:v', str(n * 10), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)[::10]
    lap = f[:, 1:-1, 1:-1] * 4 - f[:, :-2, 1:-1] - f[:, 2:, 1:-1] - f[:, 1:-1, :-2] - f[:, 1:-1, 2:]
    return float(lap.var(axis=(1, 2)).mean())

sw, sh = size(a.src); S = frames(a.src, sw, sh)
src_tc = float(np.abs(np.diff(S, axis=0)).mean())
res = {'source': {'size': [sw, sh], 'frames': len(S), 'temporal_change': round(src_tc, 3)}}
for it in a.items:
    name, p = it.split('=', 1); w, h = size(p); O = frames(p, sw, sh)
    n = min(len(O), len(S)); mse = ((O[:n] - S[:n]) ** 2).mean(axis=(1, 2, 3))
    psnr = float(np.mean(10 * np.log10(255 ** 2 / np.maximum(mse, 1e-6))))
    tc = float(np.abs(np.diff(O[:n], axis=0)).mean())
    det = lapvar(p, w, h) / max(lapvar(a.src, w, h, scale=True), 1e-6)
    res[name] = {'size': [w, h], 'frames': len(O), 'psnr_vs_source_db': round(psnr, 2), 'temporal_ratio': round(tc / src_tc, 3), 'detail_ratio_vs_lanczos': round(det, 2)}
    print(name, res[name], flush=True)
if a.json: json.dump(res, open(a.json, 'w'), indent=1)
