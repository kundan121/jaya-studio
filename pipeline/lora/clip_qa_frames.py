r"""JAY-9: prepare the Wan training clips for Continuity QA. Every 8th frame of each generated clip is cut out with
BiRefNet (as in composite.py) and placed on plain grey, so run_qa.py can crop the character the way it does on the
Bible sheets (its autocrop expects a plain background). The character's pixels are not changed.
Then run qa_wan_clips.py (comfy env) on the frame folders.

usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I clip_qa_frames.py
In : D:\studio_media\lora\<lead>\wan_clips\clips.jsonl (gen_wan_clips.py)
Out: D:\studio_media\lora\<lead>\wan_clips\qa_frames\<clip id>\f<frame>.png
"""
import json
import os
import sys

import av
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import composite as C  # noqa: E402

ROOT = r'D:\studio_media\lora'
EVERY = 8
GREY = (128, 128, 128)


def main():
    model = C.load_birefnet()
    for lead in ('hollis', 'mosh'):
        log = os.path.join(ROOT, lead, 'wan_clips', 'clips.jsonl')
        if not os.path.exists(log):
            continue
        for r in map(json.loads, open(log, encoding='utf-8')):
            if r.get('status') != 'success' or not r.get('video'):
                continue
            out = os.path.join(ROOT, lead, 'wan_clips', 'qa_frames', r['id'])
            if os.path.isdir(out) and len(os.listdir(out)) >= r['frames'] // EVERY:
                continue
            os.makedirs(out, exist_ok=True)
            with av.open(r['video']) as c:
                for i, fr in enumerate(c.decode(video=0)):
                    if i % EVERY:
                        continue
                    img = fr.to_image().convert('RGB')
                    al = C.matte(model, img)
                    Image.composite(img, Image.new('RGB', img.size, GREY), al).save(os.path.join(out, f'f{i:03d}.png'))
            print(lead, r['id'], len(os.listdir(out)), 'frames', flush=True)


if __name__ == '__main__':
    main()
