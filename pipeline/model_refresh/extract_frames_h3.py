r"""JAY-107: every 16th frame of the H3 EVALUATION-ONLY clips, named like round 2 so score_images.py / aggregate_videos.py parse them.
Source: C:\work\studio_media_r2\eval_h3\output\EVAL_H3\<test>\EVAL_H3_<test>_flash_int8_s<seed>_00001_.mp4
Out:    C:\work\studio_media_r2\eval_h3\vframes\<test>\EVAL_H3_hyperflow_flash_int8_s<seed>_<frame:05d>_.png
(model name = the take.py model, so the aggregator finds render time and peak VRAM).
usage: python.exe -I extract_frames_h3.py [--every 16]"""
import argparse, glob, os, re, subprocess
FF = r'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
SRC = r'C:\work\studio_media_r2\eval_h3\output\EVAL_H3'
OUT = r'C:\work\studio_media_r2\eval_h3\vframes'
MODEL = 'EVAL_H3_hyperflow_flash_int8'
ap = argparse.ArgumentParser(); ap.add_argument('--every', type=int, default=16); a = ap.parse_args()
for v in sorted(glob.glob(os.path.join(SRC, 'v*', '*.mp4'))):
    test = os.path.basename(os.path.dirname(v))
    seed = re.search(r'_s(\d+)_', os.path.basename(v)).group(1)
    od = os.path.join(OUT, test); os.makedirs(od, exist_ok=True)
    if glob.glob(os.path.join(od, f'{MODEL}_s{seed}_*_.png')):
        continue
    tmp = os.path.join(od, f'__tmp_{seed}_%03d.png')
    subprocess.run([FF, '-v', 'error', '-y', '-i', v, '-vf', f"select='not(mod(n\\,{a.every}))'", '-fps_mode', 'vfr', tmp], check=True)
    for i, f in enumerate(sorted(glob.glob(os.path.join(od, f'__tmp_{seed}_*.png')))):
        os.replace(f, os.path.join(od, f'{MODEL}_s{seed}_{i * a.every:05d}_.png'))
    print('frames', test, seed, flush=True)
