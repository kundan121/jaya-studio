r"""JAY-9: official-format Wan 2.2 support files that musubi-tuner needs for the Wan I2V LoRAs (the ComfyUI umt5_xxl
file uses other key names). Licence-register row "Wan2.2-I2V-A14B official-format support files" (Apache-2.0).
- models_t5_umt5-xxl-enc-bf16.pth (11.4 GB) and Wan2.1_VAE.pth from Wan-AI/Wan2.2-I2V-A14B at a pinned revision,
  downloaded with HTTP Range resume (huggingface_hub 1.x does not resume across processes), sha256 checked against
  the published LFS hash, then moved to D:\studio_media\models\wan_official\
- the google/umt5-xxl tokenizer (musubi loads it by repo id) into the HF cache D:\studio_media\tmp\hf, with
  revision='main' so offline loading finds refs/main (see check_tokenizer.py for the empty-tokenizer trap)
usage (musubi venv): D:\studio_media\envs\musubi\Scripts\python.exe -I dl_wan_support.py
"""
import hashlib
import os
import shutil
import sys
import time

import requests

os.environ['HF_HOME'] = r'D:\studio_media\tmp\hf'
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ.pop('HF_HUB_OFFLINE', None)
from huggingface_hub import snapshot_download  # noqa: E402

REPO, REV = 'Wan-AI/Wan2.2-I2V-A14B', '206a9ee1b7bfaaf8f7e4d81335650533490646a3'
FILES = {'models_t5_umt5-xxl-enc-bf16.pth': '7cace0da2b446bbbbc57d031ab6cf163a3d59b366da94e5afe36745b746fd81d',
         'Wan2.1_VAE.pth': '38071ab59bd94681c686fa51d75a1968f64e470262043be31f7a094e442fd981'}
DST = r'D:\studio_media\models\wan_official'
TMP = r'D:\studio_media\tmp\dl_wan_support'


def fetch(name, want):
    dst = os.path.join(DST, name)
    if os.path.exists(dst):
        print('present', dst, flush=True)
        return
    part = os.path.join(TMP, name + '.part')
    url = f'https://huggingface.co/{REPO}/resolve/{REV}/{name}'
    for attempt in range(40):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        try:
            r = requests.get(url, headers={'Range': f'bytes={have}-'}, stream=True, timeout=(30, 60))
            if r.status_code == 416:
                break
            if r.status_code not in (200, 206):
                sys.exit(f'{name}: HTTP {r.status_code}')
            if r.status_code == 200 and have:
                sys.exit(f'{name}: server ignored the range request')
            total = int(r.headers['Content-Range'].rsplit('/', 1)[1]) if r.status_code == 206 else int(r.headers['Content-Length'])
            print(f'{name} attempt {attempt}: have {have} of {total}', flush=True)
            with open(part, 'ab') as f:
                for c in r.iter_content(1 << 22):
                    f.write(c)
            if os.path.getsize(part) >= total:
                break
        except (requests.RequestException, OSError) as e:
            print('retry after', repr(e)[:200], flush=True)
            time.sleep(15)
    h = hashlib.sha256()
    with open(part, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    print(name, 'sha256', h.hexdigest(), 'match', h.hexdigest() == want, flush=True)
    if h.hexdigest() != want:
        sys.exit(f'{name}: checksum mismatch; file left in {TMP}')
    shutil.move(part, dst)
    print('->', dst, os.path.getsize(dst), flush=True)


os.makedirs(DST, exist_ok=True)
os.makedirs(TMP, exist_ok=True)
p = snapshot_download('google/umt5-xxl', revision='main',
                      allow_patterns=['tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json', 'spiece.model', 'config.json'])
print('tokenizer google/umt5-xxl ->', p, flush=True)
for n, w in sorted(FILES.items(), key=lambda x: x[0] != 'Wan2.1_VAE.pth'):
    fetch(n, w)
print('done', flush=True)
