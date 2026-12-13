"""JAY-62 model refresh: run one ComfyUI take and log it.

usage: python.exe -I take.py <workflow.json> --port 8190 --tag <run tag> --job <job> --model <candidate>
       [--set node.input=value ...]   (overrides, e.g. --set 8.seed=101 --set 5.text="...")

The workflow is a ComfyUI API-format JSON. Every take is appended to
D:\\studio_media\\logs\\model_refresh\\takes.jsonl with: tag, job, model, the full resolved workflow
(so seed, sampler, steps, cfg, precision and devices are all recorded), wall/exec time,
per-GPU peak memory (nvidia-smi, whole card, minus the idle baseline taken just before),
output files and their sha256. Outputs stay in D:\\studio_media\\output\\...
"""
import argparse, atexit, hashlib, json, os, subprocess, sys, threading, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gpu_release  # noqa: E402  (JAY-66)

LOG_DIR = r'D:\studio_media\logs\model_refresh'
NVSMI = 'nvidia-smi'

ap = argparse.ArgumentParser()
ap.add_argument('workflow'); ap.add_argument('--port', type=int, default=8190)
ap.add_argument('--tag', required=True); ap.add_argument('--job', required=True); ap.add_argument('--model', required=True)
ap.add_argument('--set', action='append', default=[]); ap.add_argument('--note', default='')
ap.add_argument('--keep', action='store_true', help='do not unload models before or after the take (warm-run series; '
                'the caller frees at the end, or the gpu_release idle guard does)')
ap.add_argument('--outdir', default=None, help='server output dir, to resolve output paths')
a = ap.parse_args()
BASE = f'http://127.0.0.1:{a.port}'
if not a.keep:  # JAY-66: release VRAM when the take ends, also on error or Ctrl+C (skipped if other jobs are queued)
    atexit.register(gpu_release.free_comfy, a.port, why=f'take.py {a.tag}/{a.job}/{a.model}')


def http(path, data=None):
    req = urllib.request.Request(BASE + path, data=None if data is None else json.dumps(data).encode(),
                                 headers={'Content-Type': 'application/json'})
    # JAY-79 (13 Dec 2026): card1_pace.py may suspend the server for minutes. GET polls retry on timeout for up to
    # 30 min; the one POST (/prompt) is not retried (a retry could queue the job twice) but gets a 15 min timeout.
    if data is not None:
        return json.load(urllib.request.urlopen(req, timeout=900))
    for i in range(60):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except (TimeoutError, OSError) as e:  # socket.timeout and URLError are OSError subclasses
            if i == 59: raise
            print(f'take.py: {path} no answer ({type(e).__name__}); server paced or busy, retry {i + 1}', flush=True)
            time.sleep(30)


def gpu_used():
    out = subprocess.run([NVSMI, '--query-gpu=index,memory.used,utilization.gpu', '--format=csv,noheader,nounits'],
                         capture_output=True, text=True).stdout
    r = {}
    for line in out.strip().splitlines():
        i, m, u = [x.strip() for x in line.split(',')]
        r[int(i)] = (int(m), int(u))
    return r


def coerce(v):
    try:
        return json.loads(v)
    except Exception:
        return v


wf = json.load(open(a.workflow, encoding='utf-8'))
for s in a.set:
    k, v = s.split('=', 1); node, inp = k.split('.', 1)
    wf[node]['inputs'][inp] = coerce(v)

if not a.keep:  # unload models first so every take is a cold, comparable start
    urllib.request.urlopen(urllib.request.Request(BASE + '/free', data=json.dumps(
        {'unload_models': True, 'free_memory': True}).encode(), headers={'Content-Type': 'application/json'}), timeout=900).read()  # 900: see http()
    time.sleep(5)
base = gpu_used()
peak = {i: 0 for i in base}; busy = {i: 0 for i in base}; stop = threading.Event()


def sampler():
    n = 0
    while not stop.is_set():
        for i, (m, u) in gpu_used().items():
            peak[i] = max(peak[i], m)
            if u > 30: busy[i] += 1
        n += 1; stop.wait(1)


t = threading.Thread(target=sampler, daemon=True); t.start()
t0 = time.time()
pid = http('/prompt', {'prompt': wf, 'client_id': str(uuid.uuid4())})['prompt_id']
while True:
    h = http(f'/history/{pid}')
    if pid in h and h[pid].get('status', {}).get('completed') is not None:
        st = h[pid]['status']; break
    time.sleep(2)
wall = time.time() - t0; stop.set(); t.join()
ts = {m[0]: m[1].get('timestamp') for m in st['messages'] if m[0] in ('execution_start', 'execution_success')}
exec_s = (ts['execution_success'] - ts['execution_start']) / 1000 if len(ts) == 2 else None

outs = []
outdir = a.outdir or rf'D:\studio_media\output\mr{a.port}'
for node in h[pid].get('outputs', {}).values():
    for key in ('images', 'gifs', 'videos', 'animated'):
        for it in node.get(key, []) if isinstance(node.get(key), list) else []:
            if not isinstance(it, dict) or 'filename' not in it: continue
            p = os.path.join(outdir, it.get('subfolder', ''), it['filename'])
            sha = hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
            outs.append({'path': p, 'sha256': sha})

rec = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'tag': a.tag, 'job': a.job, 'model': a.model, 'port': a.port,
       'status': st['status_str'], 'wall_s': round(wall, 1), 'exec_s': exec_s,
       'gpu_idle_mb': {i: base[i][0] for i in base}, 'gpu_peak_mb': peak,
       'gpu_peak_delta_mb': {i: peak[i] - base[i][0] for i in base}, 'gpu_busy_s': busy,
       'outputs': outs, 'note': a.note, 'workflow': wf}
if st['status_str'] != 'success':
    rec['error'] = json.dumps(st['messages'][-1])[:1500]
os.makedirs(LOG_DIR, exist_ok=True)
with open(os.path.join(LOG_DIR, 'takes.jsonl'), 'a', encoding='utf-8') as f:
    f.write(json.dumps(rec) + '\n')
print(json.dumps({k: v for k, v in rec.items() if k != 'workflow'}), flush=True)
