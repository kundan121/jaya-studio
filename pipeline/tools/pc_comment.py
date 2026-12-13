r"""Post a Markdown file as a comment on a Paperclip issue (UTF-8 safe; PowerShell 5.1 mangles non-ASCII bodies).
usage: D:\studio_media\envs\comfy\python.exe -I pc_comment.py <issue id or identifier, e.g. JAY-9> <body.md>
Needs PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID. Refuses an empty body. Prints the new comment id.
"""
import json, os, sys, urllib.request

API = os.environ["PAPERCLIP_API_URL"].rstrip("/")
API = API if API.endswith("/api") else API + "/api"
H = {"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ.get("PAPERCLIP_RUN_ID", ""),
     "Content-Type": "application/json; charset=utf-8"}
issue, path = sys.argv[1], sys.argv[2]
body = open(path, encoding="utf-8").read().strip()
assert body, "empty body"
req = urllib.request.Request(f"{API}/issues/{issue}/comments", data=json.dumps({"body": body}).encode("utf-8"), headers=H, method="POST")
r = json.load(urllib.request.urlopen(req, timeout=60))
print(r.get("id"), r.get("issueId"))
