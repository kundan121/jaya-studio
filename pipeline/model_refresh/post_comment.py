"""Post a markdown file as a comment on a Paperclip issue (UTF-8). usage: post_comment.py <ISSUE-KEY> <file.md>. Refuses an empty body."""
import json, os, sys, urllib.request
issue = sys.argv[1]; body = open(sys.argv[2], encoding='utf-8').read()
assert body.strip(), 'empty body'
base = os.environ['PAPERCLIP_API_URL'].rstrip('/')
req = urllib.request.Request(f'{base}/api/issues/{issue}/comments', data=json.dumps({'body': body}).encode('utf-8'), method='POST',
    headers={'Authorization': 'Bearer ' + os.environ['PAPERCLIP_API_KEY'], 'X-Paperclip-Run-Id': os.environ['PAPERCLIP_RUN_ID'], 'Content-Type': 'application/json'})
r = json.loads(urllib.request.urlopen(req, timeout=60).read().decode('utf-8')); print('comment', r.get('id'))
