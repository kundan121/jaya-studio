r"""JAY-9: Continuity QA on the Wan training clips (owner card 5c370399: clips are QA-filtered before training).
Runs continuity_qa\run_qa.py (checks 1-6, v1.0 profiles, local vision model) on each clip's grey-backed frame folder
from clip_qa_frames.py. A clip is kept only if its shot verdict is PASS; REVIEW, INCOMPLETE and FAIL clips are left
out (REVIEW ones are listed for the Art Director but not trained on).
Kept clips are copied with a caption (.txt, trigger word first) to D:\studio_media\lora\<lead>\wan_dataset\.

usage (comfy env; needs the GPUs free of training, the vision model holds about 23 GB):
  D:\studio_media\envs\comfy\python.exe -I qa_wan_clips.py
Writes D:\studio_media\lora\<lead>\wan_clips\qa_clips.json; shot reports in D:\studio_media\logs\continuity_qa\shots\
"""
import json
import os
import re
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'
RUN_QA = os.path.join(os.path.dirname(HERE), 'continuity_qa', 'run_qa.py')
SHOTS = r'D:\studio_media\logs\continuity_qa\shots'
ROOT = r'D:\studio_media\lora'


def main():
    for lead in ('hollis', 'mosh'):
        base = os.path.join(ROOT, lead, 'wan_clips')
        log = os.path.join(base, 'clips.jsonl')
        if not os.path.exists(log):
            continue
        ds = os.path.join(ROOT, lead, 'wan_dataset')
        os.makedirs(ds, exist_ok=True)
        res = []
        for r in map(json.loads, open(log, encoding='utf-8')):
            frames = os.path.join(base, 'qa_frames', r['id'])
            if r.get('status') != 'success' or not os.path.isdir(frames):
                continue
            sid = f"jay9wan_{r['id']}"
            rep = os.path.join(SHOTS, f'{sid}__{lead}.json')
            if not os.path.exists(rep):
                p = subprocess.run([PY, '-I', RUN_QA, frames, '--lead', lead, '--shot-id', sid, '--every', '1'],
                                   capture_output=True, text=True)
                if p.returncode:
                    print(lead, r['id'], 'QA ERROR', p.stderr[-800:], flush=True)
                    res.append({'id': r['id'], 'verdict': 'ERROR', 'kept': False})
                    continue
            q = json.load(open(rep, encoding='utf-8'))
            keep = q['verdict'] == 'PASS'
            if keep:
                dst = os.path.join(ds, re.sub(r'[^A-Za-z0-9_.-]', '_', r['id']) + '.mp4')
                shutil.copyfile(r['video'], dst)
                open(dst[:-4] + '.txt', 'w', encoding='utf-8').write(r['caption'])
            res.append({'id': r['id'], 'view': r['view'], 'background': r['background'], 'video': r['video'], 'sha256': r['sha256'],
                        'verdict': q['verdict'], 'frames_failed': q['frames_failed'], 'report': rep, 'kept': keep})
            print(lead, r['id'], q['verdict'], 'KEEP' if keep else 'DROP', q['frames_failed'], flush=True)
        json.dump({'lead': lead, 'rule': 'kept only if the run_qa.py shot verdict is PASS', 'items': res},
                  open(os.path.join(base, 'qa_clips.json'), 'w', encoding='utf-8'), indent=1)
        print(lead, 'kept', sum(x['kept'] for x in res), 'of', len(res), flush=True)


if __name__ == '__main__':
    main()
