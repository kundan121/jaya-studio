r"""Re-schedule the JAY-16 issue monitor and verify it stuck (Art Director helper).
    D:\studio_media\envs\comfy\python.exe -I reschedule_monitor.py --at 2026-11-30T18:50:00Z [--notes "text, <= 500 chars"] [--attempts-max 16] [--timeout 2026-11-30T23:30:00Z]

Why: a monitor that has fired leaves monitorNextCheckAt empty, and an issue with no monitor, no pending question and no open
run has no wake path. Every wake must call this (or finish the issue) before the run ends.
Reads PAPERCLIP_API_URL / PAPERCLIP_API_KEY / PAPERCLIP_RUN_ID / PAPERCLIP_TASK_ID from the environment; never prints the key.
Keeps executionPolicy mode/stages/commentRequired exactly as they are and replaces only the monitor block.
Exit 0 only if the PATCH echoed a non-null monitorNextCheckAt, status in_progress/in_review, an agent assignee and no user assignee.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

KIND = "external_service"
SERVICE = "ComfyUI model-sheet jobs on the studio PC"
REF = "comfyui gpu0:8188 + gpu1:8189 (hollis stripe-free rebuild, chains in hollis/v3_gpu*.out); state in characters/JAY-16_WORKLOG.md"


def call(method, path, body=None):
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    if base.endswith("/api"):
        base = base[:-4]
    req = urllib.request.Request(
        base + path,
        data=None if body is None else json.dumps(body).encode("utf-8"),
        method=method,
        headers={
            "Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"],
            "Content-Type": "application/json",
            "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"],
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:800]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--at", required=True, help="next check, UTC ISO e.g. 2026-11-30T18:50:00Z")
    ap.add_argument("--notes", default="")
    ap.add_argument("--attempts-max", type=int, default=16)
    ap.add_argument("--timeout", default="2026-11-30T23:30:00Z")
    a = ap.parse_args()
    if len(a.notes) > 500:
        sys.exit("notes must be <= 500 chars (got %d)" % len(a.notes))
    iid = os.environ["PAPERCLIP_TASK_ID"]
    st, cur = call("GET", f"/api/issues/{iid}")
    if st != 200:
        sys.exit(f"GET issue failed: {st} {cur}")
    pol = dict(cur.get("executionPolicy") or {"mode": "normal", "stages": [], "commentRequired": True})
    old = (cur.get("executionState") or {}).get("monitor") or {}
    pol["monitor"] = {
        "kind": KIND,
        "serviceName": SERVICE,
        "externalRef": REF,
        "nextCheckAt": a.at,
        "timeoutAt": a.timeout,
        "maxAttempts": a.attempts_max,
        "notes": a.notes or old.get("notes", "")[:500],
    }
    st, res = call("PATCH", f"/api/issues/{iid}", {"executionPolicy": pol})
    if st != 200 or not isinstance(res, dict):
        sys.exit(f"PATCH failed: {st} {res}")
    ok = bool(res.get("monitorNextCheckAt")) and res.get("status") in ("in_progress", "in_review") and res.get("assigneeAgentId") and not res.get("assigneeUserId")
    print(json.dumps({k: res.get(k) for k in ("status", "assigneeAgentId", "assigneeUserId", "monitorNextCheckAt", "monitorAttemptCount")}))
    mon = (res.get("executionState") or {}).get("monitor") or {}
    print("monitor:", json.dumps({k: mon.get(k) for k in ("status", "nextCheckAt", "attemptCount", "maxAttempts", "timeoutAt")}))
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
