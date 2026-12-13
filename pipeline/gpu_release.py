r"""Release GPU memory after ComfyUI and Ollama jobs (JAY-66, 7 Dec 2026). Standard library only.

ComfyUI keeps the last models in VRAM on purpose and Ollama keeps a model for its keep_alive time, so after a job
the cards stay full and other work suffers. Every job script frees what it used when it ends, error or not:

    from gpu_release import released
    with released(comfy_ports=[8190]):           # POST /free on exit (only if that server's queue is empty)
        ...run takes...
    with released(ollama=True):                  # unload the vision model on exit
        ...Continuity QA batch...

Ollama calls should also pass keep_alive=OLLAMA_KEEP_ALIVE ("60s"), so a crashed batch frees the model within a minute.

Safety: a ComfyUI /free is skipped while that server has a running or pending job (another agent's job is never
touched). ComfyUI applies /free between jobs anyway, never in the middle of one. An Ollama unload only takes effect
once the model's in-flight requests finish.

CLI:
    python.exe -I gpu_release.py --status                    VRAM per card, ComfyUI queues, loaded Ollama models
    python.exe -I gpu_release.py --comfy 8188,8189,8190 --ollama   free now (busy ComfyUI servers are skipped)
    python.exe -I gpu_release.py --watch [--idle-min 3]      idle guard: frees a ComfyUI server whose queue has been
                                                             empty, with no new job, for N minutes (once per idle
                                                             period). Started by start_servers.ps1 / start_dual.ps1.
Every action is appended to D:\studio_media\logs\gpu_release.jsonl.
"""
import argparse
import contextlib
import json
import os
import subprocess
import sys
import time
import urllib.request

COMFY_PORTS = (8188, 8189, 8190)
OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_KEEP_ALIVE = "60s"
LOG = r"D:\studio_media\logs\gpu_release.jsonl"
# The idle guard frees once per idle period. It does not test "models still loaded": with cudaMallocAsync,
# torch_vram_total in /system_stats read 96-992 MB while the card held 23 GB (JAY-66), and an extra /free on an empty
# server costs nothing.


def _log(rec):
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass
    return rec


def _http(url, data=None, timeout=15):
    req = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return json.loads(body) if body.strip() else None


def gpu_used_mb():
    """{gpu index: MiB used on the whole card} from nvidia-smi ({} if it fails)."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=30).stdout
        return {int(i): int(m) for i, m in (line.split(",") for line in out.strip().splitlines())}
    except Exception:
        return {}


# ---------------------------------------------------------------- ComfyUI
def comfy_state(port):
    """-> dict(up, busy, held_mb, last_prompt) for the ComfyUI server on port."""
    base = f"http://127.0.0.1:{port}"
    try:
        q = _http(base + "/queue")
        stats = _http(base + "/system_stats")
        hist = _http(base + "/history?max_items=1") or {}
    except Exception:
        return {"port": port, "up": False}
    held = sum(d.get("torch_vram_total", 0) for d in stats.get("devices", [])) // 2**20
    return {"port": port, "up": True, "busy": bool(q.get("queue_running") or q.get("queue_pending")),
            "held_mb": held, "last_prompt": next(iter(hist), None)}


def free_comfy(port, force=False, why="job end"):
    """POST /free (unload_models + free_memory) unless the server has queued work. Returns 'freed', 'busy' or 'down'."""
    st = comfy_state(port)
    if not st["up"]:
        res = "down"
    elif st["busy"] and not force:
        res = "busy"
    else:
        try:
            _http(f"http://127.0.0.1:{port}/free", {"unload_models": True, "free_memory": True})
            res = "freed"
        except Exception:
            res = "down"
    _log({"action": "comfy_free", "port": port, "result": res, "why": why, "held_mb_before": st.get("held_mb")})
    return res


# ---------------------------------------------------------------- Ollama
def ollama_loaded():
    try:
        return [m["name"] for m in (_http(OLLAMA_URL + "/api/ps") or {}).get("models", [])]
    except Exception:
        return []


def ollama_unload(models=None, why="batch end"):
    """Unload the given Ollama models (default: every loaded one) with keep_alive 0. Returns the names unloaded."""
    names = ollama_loaded() if models is None else [m for m in models if m in ollama_loaded()]
    for n in names:
        try:
            _http(OLLAMA_URL + "/api/generate", {"model": n, "keep_alive": 0}, timeout=60)
        except Exception:
            pass
    _log({"action": "ollama_unload", "models": names, "why": why})
    return names


# ---------------------------------------------------------------- for job scripts
@contextlib.contextmanager
def released(comfy_ports=(), ollama=False, ollama_models=None, why=None):
    """Free the listed ComfyUI servers and/or Ollama models when the block ends, including on error or Ctrl+C."""
    why = why or os.path.basename(sys.argv[0] or "job")
    try:
        yield
    finally:
        for p in comfy_ports:
            try:
                free_comfy(p, why=why)
            except Exception:
                pass
        if ollama:
            try:
                ollama_unload(ollama_models, why=why)
            except Exception:
                pass


# ---------------------------------------------------------------- idle guard
def watch(ports, idle_min, poll_s=20, exit_after_down_min=10):
    """Free a ComfyUI server once it has had an empty queue and no new job for idle_min minutes (once per idle period).
    Exits on its own once no watched server has been up for exit_after_down_min minutes (stop_servers.ps1 needs no
    extra step; the start scripts start it again)."""
    seen = {}  # port -> (last_prompt, idle_since)
    last_up = time.time()
    _log({"action": "watch_start", "ports": list(ports), "idle_min": idle_min, "pid": os.getpid()})
    while True:
        now = time.time()
        for p in ports:
            st = comfy_state(p)
            if not st["up"]:
                seen.pop(p, None)
                continue
            last_up = now
            last, since, freed = seen.get(p, (st["last_prompt"], now, False))
            if st["busy"] or st["last_prompt"] != last:
                since, freed = now, False  # new idle period starts after this job
            if not st["busy"] and not freed and now - since >= idle_min * 60:
                freed = free_comfy(p, why=f"idle {idle_min} min") == "freed"
            seen[p] = (st["last_prompt"], since, freed)
        if now - last_up >= exit_after_down_min * 60:
            _log({"action": "watch_exit", "why": f"no server up for {exit_after_down_min} min", "pid": os.getpid()})
            return
        time.sleep(poll_s)


def status():
    return {"gpu_used_mb": gpu_used_mb(), "comfy": [comfy_state(p) for p in COMFY_PORTS], "ollama": ollama_loaded()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--comfy", default="", help="comma-separated ports to free now")
    ap.add_argument("--ollama", action="store_true", help="unload every loaded Ollama model now")
    ap.add_argument("--force", action="store_true", help="free ComfyUI even with queued work (applied between jobs)")
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--ports", default=",".join(map(str, COMFY_PORTS)))
    ap.add_argument("--idle-min", type=float, default=3)
    a = ap.parse_args()
    if a.watch:
        watch([int(x) for x in a.ports.split(",") if x], a.idle_min)
    for p in filter(None, a.comfy.split(",")):
        print(p, free_comfy(int(p), force=a.force, why="manual"))
    if a.ollama:
        print("ollama unloaded:", ollama_unload(why="manual"))
    if a.status or not (a.comfy or a.ollama):
        print(json.dumps(status(), indent=1))
