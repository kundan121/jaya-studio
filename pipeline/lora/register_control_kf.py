r"""JAY-168: register Mosh's production front control A (Art Director comment faa5362a, 13 Dec 2026).
Append only, idempotent by asset_id; checks the file and its ComfyUI copy against the sha256 in controls_kf\manifest.json,
and the source against the Bible view mosh:sheet:turn_front. The 3/4 A file and both B files stay unregistered test files.
    D:\studio_media\envs\comfy\python.exe -I register_control_kf.py
"""
import csv, datetime, hashlib, io, json, os
REG = r'D:\youtube_channel\asset_register.csv'
MAN = r'D:\studio_media\lora\mosh\controls_kf\manifest.json'
AID = 'control:mosh:turn_front_ctrlA'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


it = next(x for x in json.load(open(MAN, encoding='utf-8'))['items'] if x['view'] == 'turn_front' and x['variant'] == 'A')
raw = open(REG, 'rb').read(); text = raw.decode('utf-8')
rows = list(csv.DictReader(io.StringIO(text)))
if AID in {r['asset_id'] for r in rows}:
    raise SystemExit('skip (already registered) ' + AID)
bible = next(r for r in rows if r['asset_id'] == 'mosh:sheet:turn_front')
for p, want in ((it['file'], it['sha256']), (it['comfy_input'], it['sha256']), (it['source'], it['source_sha256'])):
    got = sha(p)
    if got != want:
        raise SystemExit(f'{p}: sha256 {got} differs from manifest {want}')
if it['source_sha256'] != bible['sha256']:
    raise SystemExit('source is not the registered Bible view mosh:sheet:turn_front')
st = os.stat(it['file'])
created = datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
note = ('PRODUCTION Mosh front control (image 2) for the two-character keyframe, default in pipeline/lora/kf_two_chars.py '
        '(JAY-168, Art Director comment faa5362a, 13 Dec 2026). The approved Bible front view mosh:sheet:turn_front '
        f'(source sha256 {it["source_sha256"]}) cut with the v2c de-fringe (1 px erosion, colour decontamination, graded cap, '
        'no blur) onto flat #6E7881. Same approved art on another background: no Bible change. Cut the keyframe rim from '
        'mean 1.86 to 0.75 on seeds 700401/03/05/06. ComfyUI copy (same bytes): ' + it['comfy_input'] + '. '
        'Grey sheet kept behind --mosh-ctrl grey for comparison. Made by pipeline/lora/make_controls_kf.py; manifest ' + MAN)
nl = '\r\n' if '\r\n' in text else '\n'
out = io.StringIO()
csv.writer(out, lineterminator=nl).writerow([AID, 'control_image', 'mosh', 'v1.0-ctrlA', 'production', it['file'], it['sha256'],
                                              st.st_size, created, 'pipeline/lora/make_controls_kf.py (JAY-168)',
                                              bible['licence'], 'no', note])
with open(REG, 'ab') as f:
    f.write(('' if text.endswith('\n') else nl).encode('utf-8') + out.getvalue().encode('utf-8'))
print('add', AID, it['sha256'])
