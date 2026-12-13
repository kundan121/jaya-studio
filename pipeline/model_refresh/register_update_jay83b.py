r"""JAY-83 (8 Dec 2026, second pass): register updates asked for on the task.
 - Qwen-Image-2.1: EXCLUDED -> evaluation-only, pending commercial licence (owner on JAY-2, 7 Dec 22:06: "Feel free to use it if you think
   it is better. I am in discussion to get licence of this."). Not commercially usable.
 - ComfyUI-LTXVideo: installed (owner card f0afafb6).
 - Wan 2.2 Q8_0 GGUF: downloaded and sha256-verified.
 - New row: ComfyUI-GGUF custom nodes (owner card 3e4861ec on JAY-2).
Backs up the register to D:\studio_media\tmp first; rows are matched by exact model name; other rows are untouched.
usage: python.exe -I register_update_jay83b.py"""
import csv, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register_backup_{time.strftime("%Y%m%d_%H%M%S")}.csv')
rows = list(csv.DictReader(open(REG, encoding='utf-8', newline='')))
fields = list(rows[0].keys())
D = time.strftime('%Y-%m-%d')
def upd(model, **kw):
    hit = [r for r in rows if r['model'] == model]
    assert len(hit) == 1, (model, len(hit))
    hit[0].update(kw)
upd('Qwen-Image-2.1', licence='Qwen Research License (research or evaluation only; no commercial use)', commercial_use='NO',
    status='evaluation-only, pending commercial licence (owner negotiating, JAY-2 7 Dec 2026)',
    source_of_truth=f'Owner comment on JAY-2 2026-12-07 22:06 UTC; CEO note on JAY-83 (99177406); HF Qwen/Qwen-Image-2.1 card',
    notes='Evaluation tests only (JAY-83). Nothing made with it may be published or used as a LoRA base until the owner confirms a signed '
          'commercial licence. Plan 5.2 exclusion stays in force for production.')
upd('ComfyUI-LTXVideo custom nodes (Lightricks, GitHub)', status='installed (owner card f0afafb6, JAY-83)', downloaded=f'yes ({D}, commit ced6bad)',
    notes='Software not weights. Installed at commit ced6bad. Its GemmaAPITextEncode node calls an online API: never used.')
upd('Wan2.2-I2V-A14B HighNoise + LowNoise Q8_0 GGUF (QuantStack/Wan2.2-I2V-A14B-GGUF)',
    downloaded=f'yes ({D}, C:\\work\\studio_media_r2\\models\\diffusion_models, sha256 verified, model_checksums.csv)')
if not any(r['model'].startswith('ComfyUI-GGUF') for r in rows):
    rows.append({k: '' for k in fields} | {
        'model': 'ComfyUI-GGUF custom nodes (city96, GitHub) + gguf python package', 'function': 'Software: GGUF model loader (UnetLoaderGGUF) for Wan 2.2 Q8',
        'licence': 'Apache-2.0 (repo LICENSE); gguf package MIT', 'commercial_use': 'yes',
        'status': 'installed (owner card 3e4861ec on JAY-2, accepted 2026-12-08)', 'downloaded': f'yes ({D}, commit 6ea2651; gguf 0.19.0)',
        'source_of_truth': f'github.com/city96/ComfyUI-GGUF LICENSE read {D}', 'notes': 'Software not weights. Package list saved before install (logs\\model_refresh\\comfy_env_freeze_before_gguf_*).'})
w = csv.DictWriter(open(REG, 'w', encoding='utf-8', newline=''), fieldnames=fields); w.writeheader(); w.writerows(rows)
print('register rows:', len(rows))
