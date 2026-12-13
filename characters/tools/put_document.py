r"""Create or update a Paperclip task document from a markdown file and verify the receipt (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I put_document.py <key> "<title>" <file.md>
Uses PUT /api/issues/{issue}/documents/{key}. For an existing document it first reads latestRevisionId and sends it as baseRevisionId
(a new document sends null). Prints the saved key, revision id and body length, and exits 0 only if the saved body equals the file.
Needs PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID, PAPERCLIP_TASK_ID in the environment. The API key is never printed.
"""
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
        return e.code, e.read().decode("utf-8", "replace")[:600]


def main():
    key, title, path = sys.argv[1], sys.argv[2], sys.argv[3]
    body = open(path, encoding="utf-8").read()
    st, cur = call("GET", f"/api/issues/{ISSUE}/documents/{key}")
    base = cur.get("latestRevisionId") if st == 200 and isinstance(cur, dict) else None
    print(f"existing document: {'yes, revision ' + str(base) if base else 'no'}")
    st, res = call("PUT", f"/api/issues/{ISSUE}/documents/{key}", {"title": title, "format": "markdown", "body": body, "baseRevisionId": base})
    if st not in (200, 201) or not isinstance(res, dict):
        sys.exit(f"PUT failed: HTTP {st} {res}")
    saved = res.get("body", "")
    same = saved == body
    print(json.dumps({"http": st, "key": res.get("key"), "latestRevisionId": res.get("latestRevisionId"), "bytes": len(saved.encode("utf-8")), "body_matches_file": same}))
    if res.get("key") != key:
        print(f"WARNING: saved under a different key: {res.get('key')}")
    sys.exit(0 if same and res.get("latestRevisionId") else 3)


if __name__ == "__main__":
    main()
