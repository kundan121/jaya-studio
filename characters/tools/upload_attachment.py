r"""Upload files to the current Paperclip issue as attachments + artifact work products (JAY-16).
    D:\studio_media\envs\comfy\python.exe -I upload_attachment.py <spec.json> <links_out.json>

Same flow as the skill's paperclip-upload-artifact.sh (which needs jq, not installed on this PC), using only curl and the
Python standard library:
  1. GET  /api/issues/{issue}/attachments           reuse an attachment with the same SHA-256 and file name (no duplicates)
  2. POST /api/companies/{company}/issues/{issue}/attachments   multipart upload
  3. POST /api/issues/{issue}/work-products          type=artifact, provider=paperclip, metadata.attachmentId
spec.json: [{"key": "hollis_1_turnaround", "path": "D:\\...\\file.jpg", "title": "...", "summary": "..."}, ...]
links_out.json: {key: contentPath}  (embed as ![alt](contentPath) in a document, or link it)
Needs PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID, PAPERCLIP_COMPANY_ID, PAPERCLIP_TASK_ID in the environment.
The API key is never printed. A failing request is not retried more than once.
"""
import hashlib
import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

API = os.environ["PAPERCLIP_API_URL"].rstrip("/")
API = API if API.endswith("/api") else API + "/api"
KEY, RUN = os.environ["PAPERCLIP_API_KEY"], os.environ["PAPERCLIP_RUN_ID"]
COMPANY, ISSUE = os.environ["PAPERCLIP_COMPANY_ID"], os.environ["PAPERCLIP_TASK_ID"]
H = {"Authorization": f"Bearer {KEY}", "X-Paperclip-Run-Id": RUN}


def req(method, url, body=None):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(url, data=data, method=method, headers={**H, **({"Content-Type": "application/json"} if body is not None else {})})
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url.replace(API, '')} failed: HTTP {e.code} {e.read()[:400]!r}")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def upload(path, ctype):
    out = os.path.join(tempfile.gettempdir(), f"upl_{os.getpid()}.json")
    esc = path.replace("\\", "\\\\").replace('"', '\\"')
    cmd = ["curl", "-sS", "-X", "POST", "-w", "%{http_code}", "-o", out, f"{API}/companies/{COMPANY}/issues/{ISSUE}/attachments",
           "-H", f"Authorization: Bearer {KEY}", "-H", f"X-Paperclip-Run-Id: {RUN}", "-F", f'file=@"{esc}";type={ctype}']
    r = subprocess.run(cmd, capture_output=True, text=True)
    code = r.stdout.strip()
    body = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
    if os.path.exists(out):
        os.remove(out)
    if not code.startswith("2"):
        sys.exit(f"upload of {os.path.basename(path)} failed: HTTP {code} {body[:300]} {r.stderr[:200]}")
    return json.loads(body)


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out_path = sys.argv[2]
    links = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}
    existing = req("GET", f"{API}/issues/{ISSUE}/attachments")
    for it in spec:
        path = it["path"]
        name = os.path.basename(path)
        digest = sha(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        att = next((a for a in existing if (a.get("sha256") or "").lower() == digest and a.get("originalFilename") == name), None)
        reused = att is not None
        if not att:
            att = upload(path, ctype)
        links[it["key"]] = att["contentPath"]
        if not reused:
            wp = {"type": "artifact", "provider": "paperclip", "title": it["title"], "status": "ready_for_review", "reviewState": "none", "isPrimary": False, "healthStatus": "unknown",
                  "summary": it.get("summary"), "createdByRunId": RUN,
                  "metadata": {"attachmentId": att["id"], "contentType": ctype, "byteSize": att.get("byteSize", 0), "contentPath": att["contentPath"],
                               "openPath": att.get("openPath") or att["contentPath"], "downloadPath": att.get("downloadPath") or att["contentPath"] + "?download=1", "originalFilename": name}}
            req("POST", f"{API}/issues/{ISSUE}/work-products", wp)
        print(("reused  " if reused else "uploaded"), it["key"], att["contentPath"])
        json.dump(links, open(out_path, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
