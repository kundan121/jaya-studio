r"""POST a markdown comment on the current Paperclip issue and verify it was stored (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 post_comment.py FILE.md
Needs PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID, PAPERCLIP_TASK_ID. The API key is never printed.
Exit 0 only if the server answers 200/201 and echoes a comment id.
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

if len(sys.argv) != 2:
    sys.exit(__doc__)
body = open(sys.argv[1], encoding="utf-8").read()
req = urllib.request.Request(f"{BASE}/api/issues/{ISSUE}/comments", data=json.dumps({"body": body}).encode("utf-8"), method="POST", headers=H)
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode("utf-8") or "null")
        st = r.status
except urllib.error.HTTPError as e:
    sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
cid = res.get("id") if isinstance(res, dict) else None
print(json.dumps({"http": st, "comment_id": cid}))
sys.exit(0 if st in (200, 201) and cid else 2)
