r"""JAY-9: finish the stalled Qwen-Image-2512 bf16 download by appending the missing bytes (HTTP Range) to the partial
file left by dl_qwen2512_bf16.py, then verify the published sha256 and move it into place. huggingface_hub 1.x
names each attempt's .incomplete file differently and does not resume across processes (8 Dec 2026).
usage: D:\studio_media\envs\comfy\python.exe -I resume_qwen2512_bf16.py <partial file>"""
import hashlib
import os
import shutil
import sys
import time

import requests

REV = '1f12b17be14c89b026c51a91d67c32f84bb047bc'
URL = f'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/{REV}/split_files/diffusion_models/qwen_image_2512_bf16.safetensors'
WANT = 'cbf55390fff27dbc785046d7007b04e0c5dd7421e7ef128f2831eacb53a8e075'
DST = r'D:\studio_media\models\diffusion_models\qwen_image_2512_bf16.safetensors'
part = sys.argv[1]

for attempt in range(20):
    have = os.path.getsize(part)
    try:
        r = requests.get(URL, headers={'Range': f'bytes={have}-'}, stream=True, timeout=(30, 60), allow_redirects=True)
        if r.status_code == 416:
            break  # nothing left to fetch
        if r.status_code != 206:
            sys.exit(f'server did not honour the range request: HTTP {r.status_code}')
        total = int(r.headers['Content-Range'].rsplit('/', 1)[1])
        print(f'attempt {attempt}: have {have} of {total}', flush=True)
        with open(part, 'ab') as f:
            for chunk in r.iter_content(1 << 22):
                f.write(chunk)
        if os.path.getsize(part) >= total:
            break
    except (requests.RequestException, OSError) as e:
        print('retry after', repr(e)[:200], flush=True)
        time.sleep(15)
print('size', os.path.getsize(part), flush=True)
h = hashlib.sha256()
with open(part, 'rb') as f:
    for c in iter(lambda: f.read(1 << 24), b''):
        h.update(c)
print('sha256', h.hexdigest(), 'match', h.hexdigest() == WANT, flush=True)
if h.hexdigest() != WANT:
    sys.exit('checksum mismatch; file left in tmp')
shutil.move(part, DST)
print('->', DST, os.path.getsize(DST), flush=True)
