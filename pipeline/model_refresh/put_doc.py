"""JAY-62: PUT the model-refresh document on the current issue (adds the sample-sheet images from jay62_links.json).
Uses baseRevisionId of the existing document if there is one. Never sends an empty body. The API key is never printed."""
import json, os, sys, urllib.error, urllib.request
API = os.environ['PAPERCLIP_API_URL'].rstrip('/'); API = API if API.endswith('/api') else API + '/api'
H = {'Authorization': f"Bearer {os.environ['PAPERCLIP_API_KEY']}", 'X-Paperclip-Run-Id': os.environ['PAPERCLIP_RUN_ID'],
     'Content-Type': 'application/json; charset=utf-8'}
ISSUE = os.environ['PAPERCLIP_TASK_ID']; KEY = 'model-refresh'
T = 'D:/studio_media/tmp/'
body = open(T + 'jay62_model_refresh.md', encoding='utf-8').read()
links = json.load(open(T + 'jay62_links.json', encoding='utf-8'))
links.update(json.load(open(T + 'jay62_links2.json', encoding='utf-8')))
sheets = ('\n## Sample sheets\n\n'
          f"**Channel A keyframes from the approved sheets** (Qwen-Edit fp8 / bf16 / HiDream-O1):\n\n![Channel A reference-edit sheet]({links['jay62_sheet_A_ref_edit']})\n\n"
          f"**Hollis from prompt only:**\n\n![Prompt-only sheet]({links['jay62_sheet_A_prompt_only']})\n\n"
          f"**Anime bases for B/C from the Hugging Face search** (MOSS-Image-SFT / + anime LoRA / Z-Anime / Z-Image; row 1 bus stop, row 2 delivery rider; seed 620103):\n\n![Anime sheet v2]({links['jay62_sheet_BC_anime_v2']})\n\n"
          f"Other seeds: [bus stop, seed 620102]({links['jay62_sheet_BC_anime_t5_s620102']}) · [delivery rider, seed 620101]({links['jay62_sheet_BC_anime_t7_s620101']})\n\n"
          f"**Earlier anime bases** (Z-Anime, Z-Image, Animagine XL 4.0, Illustrious):\n\n![Anime sheet]({links['jay62_sheet_BC_anime']})\n\n"
          f"**Video tests, every 16th frame:**\n\n![Video sheet]({links['jay62_sheet_video']})\n")
body = body.replace('\n## 2. Recommended multi-GPU setup', sheets + '\n## 2. Recommended multi-GPU setup', 1)
assert len(body) > 5000


def call(method, path, data=None):
    r = urllib.request.Request(API + path, method=method, headers=H, data=None if data is None else json.dumps(data, ensure_ascii=False).encode('utf-8'))
    try:
        with urllib.request.urlopen(r, timeout=60) as resp: return resp.status, json.load(resp)
    except urllib.error.HTTPError as e: return e.code, e.read()[:500]


st, cur = call('GET', f'/issues/{ISSUE}/documents/{KEY}')
base = cur.get('latestRevisionId') if st == 200 and isinstance(cur, dict) else None
st, res = call('PUT', f'/issues/{ISSUE}/documents/{KEY}', {'title': 'Model refresh (JAY-62): recommendation per job, multi-GPU setup, test results, anime base search',
                                                          'format': 'markdown', 'body': body, 'baseRevisionId': base})
print(st, {k: res.get(k) for k in ('id', 'key', 'latestRevisionId', 'latestRevisionNumber')} if isinstance(res, dict) else res)
