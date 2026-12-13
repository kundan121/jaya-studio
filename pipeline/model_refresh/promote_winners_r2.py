r"""JAY-83: copy the owner-approved round-2 winners (card eb9ea434, 8 Dec 2026: LTX-2.5 distilled main, Wan 2.2 Q8 fallback,
RelayVSR x4, SenseNova-U1.6 for text props; weights home "free D:, then move them there") from C:\work\studio_media_r2\models
to D:\studio_media\models, verify sha256 against the recorded hash, and add a D: row to model_checksums.csv.
COPY ONLY: the C:\work originals stay. Removing them needs the owner's approval of that specific deletion.
usage: python.exe -I -X utf8 promote_winners_r2.py [--dry]"""
import csv, datetime, hashlib, os, shutil, sys
SRC, DST = r'C:\work\studio_media_r2\models', r'D:\studio_media\models'
CK = r'D:\youtube_channel\model_checksums.csv'
FILES = [
 r'diffusion_models\ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors',
 r'text_encoders\gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors',
 r'vae\ltx-2.5-video-vae-bf16.safetensors',
 r'vae\ltx-2.5-audio-vae-bf16.safetensors',
 r'latent_upscale_models\ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors',
 r'diffusion_models\Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf',
 r'diffusion_models\Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf',
 r'diffusion_models\relayvsr_x4_int8_convrot.safetensors',
 r'vae\relayvsr_flash_vae_x4_fp32.safetensors',
 r'checkpoints\sensenova_u1.6_8b_mot_bf16.safetensors',
 r'loras\sensenova_u1.6_8b_mot_8step_lora_bf16.safetensors',
]
rows = list(csv.DictReader(open(CK, encoding='utf-8-sig')))
by_path = {r['path'].lower(): r for r in rows}
dry = '--dry' in sys.argv
need = sum(os.path.getsize(os.path.join(SRC, f)) for f in FILES)
free = shutil.disk_usage('D:\\').free
print(f'to copy {need/1e9:.1f} GB, D: free {free/1e9:.1f} GB', flush=True)
assert free > need + 20e9, 'not enough room on D:'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(64 << 20), b''): h.update(b)
    return h.hexdigest()
bad = 0
for rel in FILES:
    s, d = os.path.join(SRC, rel), os.path.join(DST, rel)
    ref = by_path.get(s.lower())
    assert ref and ref['sha256'], f'no recorded hash for {s}'
    if d.lower() in by_path and os.path.exists(d) and os.path.getsize(d) == int(ref['bytes']):
        print('already verified', d, flush=True); continue
    if dry: print('would copy', s, '->', d); continue
    os.makedirs(os.path.dirname(d), exist_ok=True)
    assert not os.path.exists(d), f'{d} exists without a checksum row; not overwriting'
    tmp = d + '.copying'
    shutil.copyfile(s, tmp)
    got = sha(tmp)
    if got != ref['sha256']:
        print('SHA MISMATCH, left as', tmp, flush=True); bad += 1; continue
    os.replace(tmp, d)
    row = dict(ref); row.update(path=d, hashed_utc=datetime.datetime.utcnow().strftime('%Y-%m-%d'),
                                published_source=ref['published_source'] + '; copied from C:\\work after owner card eb9ea434')
    with open(CK, 'a', encoding='utf-8', newline='') as f:
        csv.DictWriter(f, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL).writerow(row)
    print('ok', d, got[:12], flush=True)
print('DONE bad=%d' % bad, flush=True)
