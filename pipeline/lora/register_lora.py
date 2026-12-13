r"""JAY-9: append the selected character LoRAs to asset_register.csv (sha256, bytes, settings in notes). Idempotent by asset_id.
    D:\studio_media\envs\comfy\python.exe -I register_lora.py
"""
import csv, datetime, hashlib, io, os
REG = r'D:\youtube_channel\asset_register.csv'
ROWS = [
    ('lora:hollis:edit2511', 'hollis', r'D:\studio_media\lora\hollis\edit2511\LEhollis_edit2511_ws2-000012.safetensors',
     'Selected 10 Dec 2026 (JAY-9 comment 65f3dcc3): epoch 14 (ws2 warm start from epoch 2), use at strength 0.8 with LoraLoaderModelOnly '
     'on Qwen-Image-Edit-2511, trigger LEhollis, controls turn_front__plain + turn_34__plain, canonical prompt block. '
     'At 1.0 it ignores back-view/low-angle prompts. Test: ckpt_scores_hollis.jsonl, ckpt_vlm_hollis.jsonl.'),
    ('lora:mosh:edit2511', 'mosh', r'D:\studio_media\lora\mosh\edit2511\LEmosh_edit2511_ws2.safetensors',
     'Selected 10 Dec 2026 (JAY-9 comment 65f3dcc3): final epoch 16 (ws2 warm start from epoch 2), strength 1.0, LoraLoaderModelOnly '
     'on Qwen-Image-Edit-2511, trigger LEmosh, controls turn_front__plain + turn_34__plain, canonical prompt block (no-trousers line '
     'needed: earlier epochs drew jeans). Test: ckpt_scores_mosh.jsonl, ckpt_vlm_mosh.jsonl.'),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


raw = open(REG, 'rb').read()
text = raw.decode('utf-8')
have = {r['asset_id'] for r in csv.DictReader(io.StringIO(text))}
nl = '\r\n' if '\r\n' in text else '\n'
out = io.StringIO()
w = csv.writer(out, lineterminator=nl)
for aid, ch, p, note in ROWS:
    if aid in have:
        print('skip (already registered)', aid); continue
    st = os.stat(p)
    created = datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    w.writerow([aid, 'lora', ch, 'v1.0', 'selected', p, sha(p), st.st_size, created,
                'pipeline/lora/train_qwen_edit.py (musubi-tuner, JAY-9)', 'trained on owner-approved studio masters; base Qwen-Image-Edit-2511 Apache-2.0 (licence_register.csv)',
                'no', note])
    print('add', aid)
if out.getvalue():
    with open(REG, 'ab') as f:
        f.write(('' if text.endswith(('\n',)) else nl).encode('utf-8') + out.getvalue().encode('utf-8'))
