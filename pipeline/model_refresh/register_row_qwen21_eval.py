import csv, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register_backup_{time.strftime("%Y%m%d_%H%M%S")}.csv')
rows = list(csv.DictReader(open(REG, encoding='utf-8', newline=''))); fields = list(rows[0].keys())
name = 'Qwen-Image-2.1 ComfyUI repackage (Comfy-Org/Qwen-Image-2.1: qwen_image_2.1_bf16, qwen3vl_8b_bf16 text encoder, qwen_image_2.1_vae_bf16)'
if not any(r['model'] == name for r in rows):
    rows.append({k: '' for k in fields} | {'model': name, 'function': 'EVALUATION ONLY (JAY-83): keyframes from sheets, two-character stills, backgrounds',
      'licence': 'Qwen Research License (research or evaluation only; no commercial use)', 'commercial_use': 'NO',
      'status': 'evaluation-only, pending commercial licence (owner negotiating, JAY-2 7 Dec 2026)',
      'downloaded': 'downloading 2026-12-08 to C:\\work\\studio_media_r2\\models (owner-approved test folder)',
      'source_of_truth': 'HF Comfy-Org/Qwen-Image-2.1 (rev aacf31a6, license other) + Qwen/Qwen-Image-2.1 (rev d26bb612) checked 2026-12-08; owner comment JAY-2 2026-12-07 22:06 UTC',
      'notes': 'Native ComfyUI (QwenImage21). Not to be published or used as a LoRA base until the owner confirms a signed commercial licence. '
               'The prompt-enhancer files (qwen3.5_9b_qwen_image_2.1_pe_*) are not downloaded or used.'})
    w = csv.DictWriter(open(REG, 'w', encoding='utf-8', newline=''), fieldnames=fields); w.writeheader(); w.writerows(rows); print('row added')
