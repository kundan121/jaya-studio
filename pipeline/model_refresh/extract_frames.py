r"""JAY-62: extract every Nth frame of each test video for Continuity QA scoring (score_images.py --root <out>).
Frame files are named <model>_s<seed>_<frame:05d>_.png under <out>\<test>\ so score_images parses model and seed.
usage: python.exe -I extract_frames.py [--every 16] [--out D:\studio_media\output\jay62_vframes]"""
import argparse, glob, os, re, subprocess
FF = r'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
SRC = [r'D:\studio_media\output\mr8190\jay62', r'D:\studio_media\output\gpu0\jay62', r'D:\studio_media\output\gpu1\jay62',
       r'D:\studio_media\output\mr_wsl\jay62']
ap = argparse.ArgumentParser(); ap.add_argument('--every', type=int, default=16)
ap.add_argument('--out', default=r'D:\studio_media\output\jay62_vframes')
ap.add_argument('--src', default='', help='comma-separated source roots (default: the JAY-62 roots)'); a = ap.parse_args()
if a.src: SRC = a.src.split(',')
for root in SRC:
    for v in sorted(glob.glob(os.path.join(root, 'v*', '*.mp4'))):
        test = os.path.basename(os.path.dirname(v)); name = os.path.basename(v)[:-4]
        m = re.match(r'(.+?)_s(\d+)', name)
        if not m: continue
        model, seed = m.groups()
        if 'gpu0' in root or 'gpu1' in root: model += '_par'  # one-take-per-card run
        od = os.path.join(a.out, test); os.makedirs(od, exist_ok=True)
        if glob.glob(os.path.join(od, f'{model}_s{seed}_*_.png')): continue
        tmp = os.path.join(od, f'__tmp_{model}_{seed}_%03d.png')
        subprocess.run([FF, '-v', 'error', '-y', '-i', v, '-vf', f"select='not(mod(n\\,{a.every}))'", '-fps_mode', 'vfr', tmp], check=True)
        for i, f in enumerate(sorted(glob.glob(os.path.join(od, f'__tmp_{model}_{seed}_*.png')))):
            os.replace(f, os.path.join(od, f'{model}_s{seed}_{i * a.every:05d}_.png'))
        print('frames', test, model, seed, flush=True)
