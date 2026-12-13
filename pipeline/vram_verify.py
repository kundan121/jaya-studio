r"""JAY-66: measure that VRAM goes back to idle after a job (nvidia-smi, per card).

usage: python.exe -I vram_verify.py [--wait-pid N] [--port 8190] [--workflow wf.json] [--after-s 90]
  --wait-pid  first wait for that process (e.g. a Continuity QA batch) to end, then sample for --after-s seconds:
              shows Ollama releasing the vision model (keep_alive / unload).
  --workflow  then run one cold take through take.py on --port (only when that server's queue is empty) and sample for
              --after-s seconds after it ends: shows ComfyUI releasing its models (/free).
Writes D:\studio_media\logs\vram_verify_jay66.json (or --out).
"""
import argparse, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gpu_release as g  # noqa: E402

PY = r'D:\studio_media\envs\comfy\python.exe'
OUT = r'D:\studio_media\logs\vram_verify_jay66.json'
ap = argparse.ArgumentParser()
ap.add_argument('--wait-pid', type=int); ap.add_argument('--port', type=int, default=8190)
ap.add_argument('--workflow'); ap.add_argument('--after-s', type=int, default=90); ap.add_argument('--out', default=OUT)
a = ap.parse_args()
res = {}


def snap(t0, label=''):
    return {'t': round(time.time() - t0, 1), 'clock': time.strftime('%H:%M:%S'), 'gpu_used_mb': g.gpu_used_mb(),
            'ollama': g.ollama_loaded(), 'label': label}


def alive(pid):
    r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True).stdout
    return str(pid) in r


def after(t0, secs, step=5):
    s = []
    while time.time() - t0 < secs:
        s.append(snap(t0)); time.sleep(step)
    s.append(snap(t0, 'end'))
    return s


def save():
    json.dump(res, open(a.out, 'w', encoding='utf-8'), indent=1)


if a.wait_pid:
    last = None
    while alive(a.wait_pid):
        last = snap(time.time(), 'batch running'); res.setdefault('running', []).append(last); time.sleep(10)
    t0 = time.time()
    res['ollama'] = {'batch_pid': a.wait_pid, 'last_while_running': last, 'after_exit': after(t0, a.after_s)}
    save()

if a.workflow:
    while g.comfy_state(a.port).get('busy'):
        time.sleep(15)
    t0 = time.time()
    before = snap(t0, 'before take'); before['comfy'] = g.comfy_state(a.port)
    p = subprocess.run([PY, '-I', os.path.join(HERE, 'model_refresh', 'take.py'), a.workflow, '--port', str(a.port),
                        '--tag', 'jay66_vram_verify', '--job', 'vram_release', '--model', 'qwen_image_fp8',
                        '--note', 'JAY-66 check: VRAM after the take ends'], capture_output=True, text=True)
    t1 = time.time()
    take = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 and p.stdout.strip() else {'err': p.stderr[-800:]}
    res['comfy'] = {'port': a.port, 'before': before, 'take': {k: take.get(k) for k in
                    ('status', 'wall_s', 'gpu_idle_mb', 'gpu_peak_mb', 'err')},
                    'after_take': after(t1, a.after_s), 'comfy_after': g.comfy_state(a.port)}
    save()
print(json.dumps(res, indent=1))
