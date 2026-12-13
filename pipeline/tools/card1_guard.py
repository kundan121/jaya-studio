r"""Card-1 temperature guard (JAY-9, 11 Dec 2026, owner card 348f6007: card-1 renders allowed with memory temperature
watched, stop at 100 C). Reads GPU-Z shared memory (GPU-Z must be open on the ASUS card: registry LastCardIndex=1),
logs one sample every 2 s, and when Memory Temperature >= the limit kills the given process tree (the card-1 ComfyUI
server) and writes a STOP line. Exits when the watched process ends.
    D:\studio_media\envs\comfy\python.exe -I card1_guard.py <pid> <log.jsonl> [--limit 100]"""
import argparse, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpuz_read import open_map, snap  # noqa: E402


def alive(pid):
    r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


ap = argparse.ArgumentParser(); ap.add_argument('pid', type=int); ap.add_argument('log'); ap.add_argument('--limit', type=float, default=100.0)
a = ap.parse_args()
m = open_map(60)
peak = 0.0
with open(a.log, 'a', encoding='utf-8') as f:
    data, _ = snap(m)
    f.write(json.dumps({'kind': 'info', 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'data': data,
                        'watch_pid': a.pid, 'limit': a.limit}) + '\n')
    if 'ASUS' not in str(data.get('Subvendor', '')):
        f.write(json.dumps({'kind': 'STOP', 'why': 'GPU-Z is not showing the ASUS card; refusing to guard the wrong card'}) + '\n')
        subprocess.run(['taskkill', '/PID', str(a.pid), '/T', '/F'], capture_output=True)
        sys.exit(2)
    while alive(a.pid):
        _, s = snap(m)
        mt = next((v for k, v in s.items() if k.startswith('Memory Temperature')), None)
        mt = None if mt is None or mt != mt else mt  # NaN -> None
        peak = max(peak, mt or 0)
        f.write(json.dumps({'kind': 's', 't': round(time.time(), 1), 'mem_c': mt, 'peak': peak,
                            'gpu_c': next((v for k, v in s.items() if k.startswith('GPU Temperature')), None),
                            'load': next((v for k, v in s.items() if k.startswith('GPU Load')), None)}) + '\n')
        f.flush()
        if mt is not None and mt >= a.limit:
            f.write(json.dumps({'kind': 'STOP', 'why': f'memory {mt} C >= {a.limit} C', 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}) + '\n')
            subprocess.run(['taskkill', '/PID', str(a.pid), '/T', '/F'], capture_output=True)
            sys.exit(1)
        time.sleep(2)
    f.write(json.dumps({'kind': 'end', 'peak_mem_c': peak}) + '\n')
