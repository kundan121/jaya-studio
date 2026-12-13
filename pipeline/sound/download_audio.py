"""JAY-78: download the audio models at pinned revisions, verify every LFS file's sha256 against Hugging Face,
and append rows to model_checksums.csv. Refuses anything whose licence-register row is not commercial_use=yes.
usage: python.exe -I download_audio.py [ace|moss|tts ...]"""
import csv, hashlib, json, os, sys, time, urllib.request
from huggingface_hub import hf_hub_download

M = r'D:\studio_media\models'
REG = r'D:\youtube_channel\licence_register.csv'
CK = r'D:\youtube_channel\model_checksums.csv'
SETS = {
    'ace': dict(repo='Comfy-Org/ace_step_1.5_ComfyUI_files', rev='371bb1680f8c88d8c1083f6ffb6330d3d55bff76',
                reg='ACE-Step 1.5 XL SFT bf16 + qwen_0.6b_ace15 / qwen_4b_ace15 + ace_1.5_vae (Comfy-Org/ace_step_1.5_ComfyUI_files repackage)',
                files={'split_files/diffusion_models/acestep_v1.5_xl_sft_bf16.safetensors': 'diffusion_models',
                       'split_files/text_encoders/qwen_0.6b_ace15.safetensors': 'text_encoders',
                       'split_files/text_encoders/qwen_4b_ace15.safetensors': 'text_encoders',
                       'split_files/vae/ace_1.5_vae.safetensors': 'vae'}),
    'moss': dict(repo='OpenMOSS-Team/MOSS-SoundEffect-v2.0', rev='517659da401f2702565ddafda9379efc7ccfc6ab',
                 reg='MOSS-SoundEffect-v2.0 (OpenMOSS-Team, rev 517659da; DiT + Qwen3-1.7B text encoder + DAC VAE)',
                 snapshot=r'audio\moss_soundeffect_v2'),
    'tts': dict(repo='Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', rev='5ecdb67327fd37bb2e042aab12ff7391903235d3',
                reg='Qwen3-TTS-12Hz-1.7B-VoiceDesign (Qwen, rev 5ecdb673; includes the 12Hz speech tokenizer)',
                snapshot=r'audio\qwen3_tts_voicedesign'),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def tree(repo, rev):
    url = f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true'
    return json.load(urllib.request.urlopen(url))['siblings']


reg = {r['model']: r for r in csv.DictReader(open(REG, encoding='utf-8-sig'))}
for key in sys.argv[1:] or ['ace', 'moss', 'tts']:
    s = SETS[key]
    if reg.get(s['reg'], {}).get('commercial_use') != 'yes':
        print('REFUSED', key, 'register row missing or not commercial_use=yes', flush=True); continue
    sib = tree(s['repo'], s['rev'])
    if 'files' in s:
        wanted = [(x, os.path.join(M, s['files'][x['rfilename']], os.path.basename(x['rfilename']))) for x in sib if x['rfilename'] in s['files']]
    else:
        root = os.path.join(M, s['snapshot'])
        wanted = [(x, os.path.join(root, x['rfilename'].replace('/', os.sep))) for x in sib if not x['rfilename'].startswith('.')]
    for x, dest in wanted:
        if os.path.exists(dest + '.verified'):
            print('ok (already verified)', dest, flush=True); continue
        t0 = time.time()
        for attempt in range(5):
            try:
                p = hf_hub_download(s['repo'], x['rfilename'], revision=s['rev'], local_dir=os.path.join(M, '_dl_' + key))
                break
            except Exception as e:  # network hiccup: retry
                print('retry', attempt + 1, x['rfilename'], e, flush=True); time.sleep(15)
        else:
            print('FAILED', x['rfilename'], flush=True); continue
        lfs = (x.get('lfs') or {}).get('sha256')
        got = sha(p)
        if lfs and got != lfs:
            print('HASH MISMATCH', x['rfilename'], got, '(left in _dl_ folder, not used)', flush=True); continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        os.replace(p, dest)
        open(dest + '.verified', 'w').write(got)
        size = os.path.getsize(dest)
        if size > 1_000_000:  # weights: record in model_checksums.csv
            with open(CK, 'a', newline='', encoding='utf-8') as f:
                csv.writer(f, quoting=csv.QUOTE_ALL).writerow([
                    dest, size, got, 'yes' if lfs else 'n/a (non-LFS)',
                    f'HF {s["repo"]} rev {s["rev"][:8]} (Hugging Face LFS oid via model_info API, fetched {time.strftime("%Y-%m-%d")})',
                    time.strftime('%Y-%m-%d'), s['reg'], 'JAY-78'])
        print(f'ok {dest} {size/1e9:.2f} GB {time.time()-t0:.0f}s', 'sha256 verified' if lfs else 'small file', flush=True)
    print('SET DONE', key, flush=True)
print('ALL DONE', flush=True)
