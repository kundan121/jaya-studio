r"""JAY-9: download the two bf16 LTX-2.5 files the LTX-2 trainer needs (owner card 9c9f206f, 9 Dec 2026).

  diffusion_models/ltx-2.5-22b-dev-transformer-bf16.safetensors  (39.1 GB)
  text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors     (24.5 GB)
from Lightricks/LTX-2.5 (gated; terms accepted by the owner on JAY-83) into D:\studio_media\models\<sub>\.

The owner's read token (agent secret hf_token, delivery api) is fetched at start, given to curl on stdin only, never
printed or written. Each file is downloaded to <name>.part with curl -C - (resume within this run), then its sha256 is
compared with the LFS oid from the Hub API at a pinned revision; only a match is renamed into place, plus a .verified file.
Run detached:  Start-Process D:\studio_media\envs\comfy\python.exe '-I','-X','utf8',<this> -RedirectStandardOutput <log>
"""
import hashlib, json, os, subprocess, sys, time, urllib.request

REPO = 'Lightricks/LTX-2.5'
FILES = [('diffusion_models/ltx-2.5-22b-dev-transformer-bf16.safetensors', r'E:\studio_media_overflow\models\diffusion_models'),
         ('text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors', r'D:\studio_media\models\text_encoders')]
CURL = r'C:\Windows\System32\curl.exe'

base = os.environ['PAPERCLIP_API_URL'].rstrip('/')
if base.endswith('/api'):
    base = base[:-4]
req = urllib.request.Request(f'{base}/api/agents/me/secrets/hf_token/value', method='POST', data=b'',
                             headers={'Authorization': 'Bearer ' + os.environ['PAPERCLIP_API_KEY']})
with urllib.request.urlopen(req, timeout=30) as r:
    body = json.loads(r.read().decode('utf-8'))
tok = body.get('value') or (body.get('secret') or {}).get('value') or ''
if not tok:
    sys.exit('no hf_token value returned')
print('hf_token fetched (value not shown)', flush=True)

q = urllib.request.Request(f'https://huggingface.co/api/models/{REPO}?blobs=true', headers={'Authorization': 'Bearer ' + tok})
info = json.loads(urllib.request.urlopen(q, timeout=60).read().decode('utf-8'))
rev = info['sha']
oid = {s['rfilename']: (s.get('lfs') or {}).get('sha256') for s in info['siblings']}
size = {s['rfilename']: s.get('size') for s in info['siblings']}
print('revision', rev, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


ok = True
for rf, d in FILES:
    dst = os.path.join(d, os.path.basename(rf))
    if os.path.exists(dst):
        print('exists, skipped:', dst, flush=True)
        continue
    part = dst + '.part'
    url = f'https://huggingface.co/{REPO}/resolve/{rev}/{rf}'
    for attempt in range(1, 31):
        cfg = f'header = "Authorization: Bearer {tok}"\nurl = "{url}"\noutput = "{part.replace(chr(92), "/")}"\n'
        t0 = time.time()
        r = subprocess.run([CURL, '-L', '-sS', '--fail', '-C', '-', '--retry', '5', '--speed-limit', '100000', '--speed-time', '120',
                            '-K', '-'], input=cfg.encode(), capture_output=True)
        have = os.path.getsize(part) if os.path.exists(part) else 0
        print(f'{rf}: attempt {attempt} rc {r.returncode} {have / 1e9:.2f}/{size[rf] / 1e9:.2f} GB in {time.time() - t0:.0f}s '
              f'{r.stderr.decode(errors="replace").strip()[:200]}', flush=True)
        if have == size[rf]:
            break
        time.sleep(10)
    if not os.path.exists(part) or os.path.getsize(part) != size[rf]:
        print('FAILED size', rf, flush=True); ok = False; continue
    h = sha(part)
    if h != oid[rf]:
        print(f'FAILED sha256 {rf}: {h} != {oid[rf]} (kept as .part)', flush=True); ok = False; continue
    os.replace(part, dst)
    open(dst + '.verified', 'w').write(h)
    print(f'VERIFIED {dst} sha256 {h} size {size[rf]} rev {rev}', flush=True)
print('ALL DONE' if ok else 'DONE WITH FAILURES', flush=True)
sys.exit(0 if ok else 1)
