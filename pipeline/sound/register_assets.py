"""JAY-78: append every finished sound take (metrics.csv) to asset_register.csv with sha256 (append only, idempotent).
The raw take's sha256 and the settings JSON path go in the notes so seed and settings stay traceable.
usage: comfy\\python.exe -I register_assets.py"""
import csv, datetime, hashlib, json, os

REG = r'D:\youtube_channel\asset_register.csv'
ROOT = r'D:\studio_media\output\jay78'
LIC = {'voice': 'Qwen3-TTS-12Hz-1.7B-VoiceDesign: Apache-2.0 (licence_register.csv)',
       'sfx': 'MOSS-SoundEffect-v2.0: Apache-2.0 (licence_register.csv)',
       'music': 'ACE-Step 1.5 XL SFT: MIT (licence_register.csv)'}
SCRIPT = {'voice': 'voice_gen.py', 'sfx': 'sfx_gen.py', 'music': 'music_gen.py'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


have = {r['asset_id'] for r in csv.DictReader(open(REG, encoding='utf-8-sig'))}
fields = next(csv.reader(open(REG, encoding='utf-8-sig')))
rows = list(csv.DictReader(open(os.path.join(ROOT, 'metrics.csv'), encoding='utf-8')))
raw_ext = {'voice': '.wav', 'sfx': '.wav', 'music': '.flac'}
add = []
for m in rows:
    if not m['out']:
        continue
    kind = m['kind']; take = m['take']
    aid = f'sound:{kind}:{take}'
    if aid in have:
        continue
    raw_name = take.replace('M04_hum_', 'M04_hum_raw_').replace('e05_cue_loop', 'e05_cue')
    raw = os.path.join(ROOT, kind, raw_name + raw_ext[kind])
    js = os.path.splitext(raw)[0] + '.json'
    meta = json.load(open(js))
    ch = 'hollis' if take.startswith('H') or take.startswith('hollis') else 'mosh' if take.startswith('M') or take.startswith('mosh') else ''
    note = (f"E05 pilot candidate, owner picks on the JAY-78 listening sheet. Seed {meta['seed']}; settings {js}; "
            f"raw take {raw} sha256 {sha(raw)}. Measured: {m['seconds']} s"
            + (f", median f0 {m['f0_median']} Hz" if m['f0_median'] else '') + f". Bible check: {m['check'] or 'n/a'}."
            + (f" {m['notes']}." if m['notes'] else ''))
    if kind == 'voice':
        note += ' Designed voice from the Bible v1.0 section 6 design text, no reference audio (no cloning).'
    add.append({'asset_id': aid, 'kind': f'sound_{kind}', 'character': ch, 'version': 'v1.0-candidate', 'state': 'candidate',
                'path': m['out'], 'sha256': sha(m['out']), 'bytes': os.path.getsize(m['out']),
                'created_utc': datetime.datetime.fromtimestamp(os.path.getmtime(m['out']), datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'produced_by': f"pipeline/sound/{SCRIPT[kind]} + postproc.py (JAY-78)", 'licence': LIC[kind],
                'backed_up': 'no', 'notes': note})
raw_bytes = open(REG, 'rb').read()
with open(REG, 'a', newline='', encoding='utf-8') as f:
    if not raw_bytes.endswith(b'\n'):
        f.write('\r\n')
    w = csv.DictWriter(f, fieldnames=fields)
    w.writerows(add)
print('registered', len(add), 'assets')
