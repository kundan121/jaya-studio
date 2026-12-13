r"""PATCH the current Paperclip issue (status, comment, monitor) and verify the echo (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I issue_update.py [--status in_review|in_progress|done|blocked] [--comment-file FILE.md] [--clear-monitor]
--comment-file   markdown comment body, sent with the PATCH (newlines preserved)
--clear-monitor  keep executionPolicy mode/stages/commentRequired, drop the monitor block (use only when another wake path exists,
                 e.g. a saved pending question card with continuationPolicy wake_assignee)
Exit 0 only if the echoed status matches what was asked and, with --clear-monitor, monitorNextCheckAt is null.
Needs PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID, PAPERCLIP_TASK_ID. The API key is never printed.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ["PAPERCLIP_API_URL"].rstrip("/")
BASE = BASE[:-4] if BASE.endswith("/api") else BASE
ISSUE = os.environ["PAPERCLIP_TASK_ID"]
H = {"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"], "Content-Type": "application/json"}


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode("utf-8"), method=method, headers=H)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:700]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status")
    ap.add_argument("--comment-file")
    ap.add_argument("--clear-monitor", action="store_true")
    a = ap.parse_args()
    body = {}
    if a.status:
        body["status"] = a.status
    if a.comment_file:
        body["comment"] = open(a.comment_file, encoding="utf-8").read()
    if a.clear_monitor:
        st, cur = call("GET", f"/api/issues/{ISSUE}")
        if st != 200:
            sys.exit(f"GET failed: {st} {cur}")
        pol = dict(cur.get("executionPolicy") or {"mode": "normal", "stages": [], "commentRequired": True})
        pol.pop("monitor", None)
        body["executionPolicy"] = pol
    if not body:
        sys.exit("nothing to update")
    st, res = call("PATCH", f"/api/issues/{ISSUE}", body)
    if st != 200 or not isinstance(res, dict):
        sys.exit(f"PATCH failed: HTTP {st} {res}")
    summary = {k: res.get(k) for k in ("status", "assigneeAgentId", "assigneeUserId", "monitorNextCheckAt")}
    print(json.dumps(summary))
    ok = (not a.status or res.get("status") == a.status) and (not a.clear_monitor or not res.get("monitorNextCheckAt"))
    print("verified" if ok else "NOT VERIFIED: the echo does not match the request")
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
