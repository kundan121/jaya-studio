r"""JAY-168: append CANDIDATE (not production) LoRA rows to asset_register.csv. Idempotent by asset_id; append only.
Art Director comment ac37b538 (12 Dec 2026): record Mosh v2c epoch 16 as a candidate so the v2d warm start has a
registered parent. Production stays lora:mosh:edit2511 (ws2 e16).
    D:\studio_media\envs\comfy\python.exe -I register_lora_candidate.py
"""
import csv, datetime, hashlib, io, os
REG = r'D:\youtube_channel\asset_register.csv'
ROWS = [
    ('lora:mosh:edit2511_v2c_e16', 'mosh', 'v2c-e16', 'candidate',
     r'D:\studio_media\lora\mosh\edit2511_v2c\LEmosh_edit2511_v2c_from14.safetensors',
     '2d110bb2d61a6a115eab63ab93ec3e456d8535908f3e95ca0822cb7af0261cd4',
     'CANDIDATE, NOT PRODUCTION (JAY-168, Art Director comment ac37b538, 12 Dec 2026). Mosh Edit-2511 LoRA retrained on the '
     'de-fringed set dataset_v2c_qa, rank 16, lr 5e-5, seed 670101, true epoch 16 (resumed segment from epoch 14). Item 4: '
     'QA PASS both seeds; rim 0.77/0.88 vs clean 0.42; light rim still visible at 4x on s700401 -> not approvable. '
     'Parent of the v2d warm start. Settings: edit2511_v2c\\run_v2c*.json; tests: logs\\lora\\v2c_pause_test_status.jsonl.'),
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
for aid, ch, ver, state, p, want, note in ROWS:
    if aid in have:
        print('skip (already registered)', aid); continue
    got = sha(p)
    if got != want:
        raise SystemExit(f'{p}: sha256 {got} differs from the posted {want}')
    st = os.stat(p)
    created = datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    w.writerow([aid, 'lora', ch, ver, state, p, got, st.st_size, created,
                'pipeline/lora/train_qwen_edit.py (musubi-tuner, JAY-168)',
                'trained on owner-approved studio masters; base Qwen-Image-Edit-2511 Apache-2.0 (licence_register.csv)', 'no', note])
    print('add', aid)
if out.getvalue():
    with open(REG, 'ab') as f:
        f.write(('' if text.endswith('\n') else nl).encode('utf-8') + out.getvalue().encode('utf-8'))
