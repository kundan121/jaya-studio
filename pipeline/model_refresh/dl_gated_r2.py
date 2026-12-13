"""JAY-83: fetch the gated round-2 files (DINOv3, LTX-2.5, Refine-Details LoRA).

The owner's read token is the agent secret `hf_token` (delivery: api). It is fetched from
POST /api/agents/me/secrets/hf_token/value at start, passed only in the child's environment,
and never printed, logged or written to disk. download_r2.py hands it to curl via stdin.
Run detached: Start-Process ... -RedirectStandardOutput <log>.
"""
import json, os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'D:\studio_media\envs\comfy\python.exe'

base = os.environ['PAPERCLIP_API_URL'].rstrip('/')
if base.endswith('/api'):
    base = base[:-4]
req = urllib.request.Request(f'{base}/api/agents/me/secrets/hf_token/value', method='POST', data=b'',
                             headers={'Authorization': 'Bearer ' + os.environ['PAPERCLIP_API_KEY']})
with urllib.request.urlopen(req, timeout=30) as r:
    body = json.loads(r.read().decode('utf-8'))
tok = body.get('value') or (body.get('secret') or {}).get('value') or ''
if not tok:
    print('no hf_token value returned (keys: %s)' % sorted(body), flush=True); sys.exit(2)
print('hf_token fetched (value not shown)', flush=True)

# Quick auth check against the two gated repos before the long download (HEAD on a small file).
for repo, f in [('facebook/dinov3-vitl16-pretrain-lvd1689m', 'config.json'), ('Lightricks/LTX-2.5', 'README.md'),
                ('Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details', 'README.md')]:
    q = urllib.request.Request(f'https://huggingface.co/{repo}/resolve/main/{f}', method='HEAD',
                               headers={'Authorization': 'Bearer ' + tok})
    try:
        with urllib.request.urlopen(q, timeout=30) as r:
            print(f'access ok: {repo} (HTTP {r.status})', flush=True)
    except urllib.error.HTTPError as e:
        print(f'access DENIED: {repo} (HTTP {e.code})', flush=True)

env = dict(os.environ, HF_TOKEN=tok)
args = [PY, '-I', '-X', 'utf8', os.path.join(HERE, 'download_r2.py'), 'gated', '--allow-conditional'] + sys.argv[1:]
sys.exit(subprocess.run(args, env=env).returncode)
