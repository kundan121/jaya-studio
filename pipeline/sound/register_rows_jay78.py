"""JAY-78: add the audio model and software rows to licence_register.csv before first use (append only, skips rows already present)."""
import csv

REG = r'D:\youtube_channel\licence_register.csv'
CARD = 'approved-by-owner 2026-12-08 (JAY-78 card c3a8d339)'
ROWS = [
    ['ACE-Step 1.5 XL SFT bf16 + qwen_0.6b_ace15 / qwen_4b_ace15 + ace_1.5_vae (Comfy-Org/ace_step_1.5_ComfyUI_files repackage)',
     'Music (motifs, E05 cue)', 'MIT (upstream ACE-Music/acestep-v15-xl-sft, acestep-5Hz-lm-4B, acestep-5Hz-lm-0.6B); repackage tagged Apache-2.0',
     'yes', 'approved-per-plan (row "ACE-Step 1.5 / XL", plan 5.2)', 'pending (JAY-78)',
     'HF ACE-Music/acestep-v15-xl-sft licence tag mit (rev d06de46b), acestep-5Hz-lm-4B mit, Comfy-Org/ace_step_1.5_ComfyUI_files rev 371bb168 apache-2.0; checked 2026-12-08',
     'Runs natively in the studio ComfyUI (comfy_extras/nodes_ace.py, template audio_ace_step1_5_xl_sft). Files: diffusion_models/acestep_v1.5_xl_sft_bf16, text_encoders/qwen_0.6b_ace15 + qwen_4b_ace15, vae/ace_1.5_vae. sha256 in model_checksums.csv.'],
    ['MOSS-SoundEffect-v2.0 (OpenMOSS-Team, rev 517659da; DiT + Qwen3-1.7B text encoder + DAC VAE)',
     'Sound effects (E05 SFX, prop sounds)', 'Apache-2.0', 'yes', 'approved-per-plan (row "MOSS-SoundEffect v2.0", plan 5.2)', 'pending (JAY-78)',
     'HF OpenMOSS-Team/MOSS-SoundEffect-v2.0 README + licence tag apache-2.0, rev 517659da401f2702565ddafda9379efc7ccfc6ab; base_model Qwen/Qwen3-1.7B (Apache-2.0); checked 2026-12-08',
     'Weights in D:\\studio_media\\models\\audio\\moss_soundeffect_v2. Run in envs\\audio_sfx.'],
    ['Qwen3-TTS-12Hz-1.7B-VoiceDesign (Qwen, rev 5ecdb673; includes the 12Hz speech tokenizer)',
     'Designed non-verbal voices (Hollis, Mosh)', 'Apache-2.0', 'yes', 'approved-per-plan (row "Qwen3-TTS", plan 5.2)', 'pending (JAY-78)',
     'HF Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign licence tag apache-2.0, rev 5ecdb67327fd37bb2e042aab12ff7391903235d3; checked 2026-12-08',
     'Voice design from text only (Bible section 6 design text). No reference audio, never clone a real person. Weights in D:\\studio_media\\models\\audio\\qwen3_tts_voicedesign. Run in envs\\audio_tts.'],
    ['MOSS-TTS repo, moss_soundeffect_v2 package (OpenMOSS, git 6d24d68)',
     'Inference code for MOSS-SoundEffect', 'Apache-2.0', 'yes', CARD, 'pending (JAY-78)',
     'github.com/OpenMOSS/MOSS-TTS licence Apache-2.0 (GitHub API), main commit 6d24d68d3cb785c9ce8b627e18e1ae83c162c7f0; checked 2026-12-08',
     'Software not weights. D:\\studio_media\\tools\\MOSS-TTS at the pinned commit, own venv D:\\studio_media\\envs\\audio_sfx. No drivers, services or system settings changed.'],
    ['qwen-tts 0.1.1 (PyPI) + music21 10.5.2 (PyPI)',
     'Inference code for Qwen3-TTS; melody corpus for the hum originality check', 'Apache-2.0 (qwen-tts); BSD-3-Clause (music21)', 'yes', CARD, 'pending (JAY-78)',
     'PyPI metadata licence_expression, checked 2026-12-08',
     'Software not weights. Own venv D:\\studio_media\\envs\\audio_tts. music21 corpus is used only for comparison, never in output. No drivers, services or system settings changed.'],
]
have = {r['model'] for r in csv.DictReader(open(REG, encoding='utf-8-sig'))}
raw = open(REG, 'rb').read()
with open(REG, 'a', newline='', encoding='utf-8') as f:
    if not raw.endswith(b'\n'):
        f.write('\r\n')
    w = csv.writer(f)
    for r in ROWS:
        if r[0] in have:
            print('exists', r[0]); continue
        w.writerow(r); print('added', r[0])
