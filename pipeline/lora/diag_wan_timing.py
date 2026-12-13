r"""JAY-9 diagnostic: how long did JAY-62's Wan 2.2 I2V takes run, and how big are the LoRA dataset images?"""
import glob
import json

from PIL import Image

for line in open(r'D:\studio_media\logs\model_refresh\takes.jsonl', encoding='utf-8'):
    t = json.loads(line)
    s = json.dumps(t)
    if 'wan22' in s and ('i2v' in s or 'flf2v' in s):
        print({k: t.get(k) for k in ('model', 'test', 'status', 'seconds', 'elapsed', 'duration_s', 'port', 'note') if k in t} or s[:300])
for lead in ('hollis', 'mosh'):
    sizes = {}
    for f in glob.glob(rf'D:\studio_media\lora\{lead}\dataset_qa\*.png'):
        sizes.setdefault(Image.open(f).size, []).append(f.rsplit('\\', 1)[1][:24])
    print(lead, {k: len(v) for k, v in sizes.items()})
