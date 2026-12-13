"""JAY-83: PUT a markdown file as the model-refresh-r2 document on the current issue.
usage: put_doc_r2.py <file.md> "<change summary>"
Uses baseRevisionId when the document exists. Refuses an empty body. Re-GETs and compares after the PUT. Never prints the API key."""
import json, os, sys, urllib.error, urllib.request
API = os.environ['PAPERCLIP_API_URL'].rstrip('/') + '/api'
H = {'Authorization': f"Bearer {os.environ['PAPERCLIP_API_KEY']}", 'X-Paperclip-Run-Id': os.environ['PAPERCLIP_RUN_ID'],
     'Content-Type': 'application/json; charset=utf-8'}
ISSUE = os.environ['PAPERCLIP_TASK_ID']; KEY = 'model-refresh-r2'
body = open(sys.argv[1], encoding='utf-8').read()
assert len(body.strip()) > 1000, 'body too short / empty'
def call(method, path, data=None):
    req = urllib.request.Request(API + path, data=None if data is None else json.dumps(data).encode('utf-8'), method=method, headers=H)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.loads(r.read().decode('utf-8'))
base = None
try:
    _, cur = call('GET', f'/issues/{ISSUE}/documents/{KEY}'); base = cur.get('latestRevisionId')
except urllib.error.HTTPError as e:
    if e.code != 404: raise
doc = {'title': 'Model refresh round 2 (JAY-83): survey, tests, recommendation per job', 'format': 'markdown', 'body': body,
       'changeSummary': sys.argv[2] if len(sys.argv) > 2 else 'update'}
if base: doc['baseRevisionId'] = base
try:
    st, res = call('PUT', f'/issues/{ISSUE}/documents/{KEY}', doc)
except urllib.error.HTTPError as e:
    sys.exit(f'PUT failed: HTTP {e.code} {e.read().decode("utf-8", "replace")[:400]}')
_, chk = call('GET', f'/issues/{ISSUE}/documents/{KEY}')
print('HTTP', st, 'revision', chk.get('latestRevisionNumber'), 'match', chk.get('body') == body, 'len', len(body))
