r"""JAY-9: every 16th frame of the EVALUATION-ONLY pi-H3 / H3 Flash FL2VA clips, named like round 2 so score_images.py and
colour_matched_rescore.py can use them. Frames stay under C:\work\studio_media_r2\eval_h3 (MiniMax H3 licence V.3: never training data).
  EVAL_PIH3\<test>\EVAL_PIH3_<test>_4step_s<seed>_00001_.mp4            -> vframes\<test>\EVAL_PIH3_4step_s<seed>_<frame>_.png
  EVAL_H3\<test>\EVAL_H3_<test>_flash_fl2va_int8_s<seed>_00001_.mp4     -> vframes\<test>\EVAL_H3_hyperflow_flash_fl2va_int8_s<seed>_<frame>_.png
usage: python.exe -I extract_frames_eval.py [--every 16]"""
import argparse, glob, os, re, subprocess
FF = r'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
E = r'C:\work\studio_media_r2\eval_h3'
OUT = os.path.join(E, 'vframes')
SETS = [(os.path.join(E, 'output', 'EVAL_PIH3', 'v*', 'EVAL_PIH3_*_4step_s*_.mp4'), 'EVAL_PIH3_4step'),
        (os.path.join(E, 'output', 'EVAL_H3', 'v*', 'EVAL_H3_*_flash_fl2va_int8_s*_.mp4'), 'EVAL_H3_hyperflow_flash_fl2va_int8')]
ap = argparse.ArgumentParser(); ap.add_argument('--every', type=int, default=16); a = ap.parse_args()
for pat, model in SETS:
    for v in sorted(glob.glob(pat)):
        test = os.path.basename(os.path.dirname(v))
        seed = re.search(r'_s(\d+)_', os.path.basename(v)).group(1)
        od = os.path.join(OUT, test); os.makedirs(od, exist_ok=True)
        if glob.glob(os.path.join(od, f'{model}_s{seed}_*_.png')):
            continue
        tmp = os.path.join(od, f'__tmp_{model}_{seed}_%03d.png')
        subprocess.run([FF, '-v', 'error', '-y', '-i', v, '-vf', f"select='not(mod(n\\,{a.every}))'", '-fps_mode', 'vfr', tmp], check=True)
        for i, f in enumerate(sorted(glob.glob(os.path.join(od, f'__tmp_{model}_{seed}_*.png')))):
            os.replace(f, os.path.join(od, f'{model}_s{seed}_{i * a.every:05d}_.png'))
        print('frames', model, test, seed, flush=True)
