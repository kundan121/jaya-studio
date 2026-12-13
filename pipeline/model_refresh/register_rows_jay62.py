"""JAY-62: add model-refresh candidates to licence_register.csv (append only; one-off, idempotent by model name).
Also annotates the Illustrious-XL v0.1 rows with the FAIPL finding (commercial_use -> conditional). No row is removed."""
import csv, io, os, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
D = '2026-12-07'
S = 'candidate-JAY-62 (not approved; owner approves line-up)'
rows = [
 # model, function, licence, commercial_use, status, downloaded, source_of_truth, notes
 ('qwen_image_2512 (Comfy-Org repackage; Qwen/Qwen-Image-2512)', 'Keyframes A (newer Qwen-Image)', 'Apache-2.0', 'yes', S, 'no',
  f'HF Qwen/Qwen-Image-2512 (rev 25468b98, license apache-2.0) + Comfy-Org/Qwen-Image_ComfyUI (rev 1f12b17b, apache-2.0) checked {D}',
  'Released 31 Dec 2025. Not Qwen-Image-2.1 (excluded). 20B: bf16 40.9 GB / fp8 20.4 GB. Native ComfyUI. LoRA: ai-toolkit, musubi, diffusion-pipe, OneTrainer.'),
 ('qwen_image_edit_2511_bf16 (Comfy-Org repackage)', 'Image edit / multi-reference (full precision)', 'Apache-2.0', 'yes', S, 'no',
  f'HF Comfy-Org/Qwen-Image-Edit_ComfyUI (rev f68ace85, apache-2.0) + Qwen/Qwen-Image-Edit-2511 checked {D}',
  'Same model as the approved fp8mixed file, at bf16 (40.9 GB) for the precision test.'),
 ('qwen_2.5_vl_7b (bf16, Comfy-Org repackage)', 'Qwen-Image text encoder (full precision)', 'Apache-2.0', 'yes', S, 'no',
  f'HF Comfy-Org/Qwen-Image_ComfyUI (rev 1f12b17b, apache-2.0) checked {D}', 'Support file, 16.6 GB, for text encoder on the second GPU.'),
 ('HiDream-O1-Image (+Dev) (HiDream-ai; Comfy-Org repackage)', 'Keyframes A alt / multi-reference edit', 'MIT', 'yes', S, 'no',
  f'HF HiDream-ai/HiDream-O1-Image (rev 0b0901d9, license mit) + Comfy-Org/HiDream-O1-Image (rev 7b75f4cd, mit) checked {D}',
  'Released 8 May 2026. 8B pixel-space, no separate VAE/TE. bf16 16.4 GB / fp8 8.1 GB. Native ComfyUI. Optional prompt agent uses Gemma (Gemma terms; not used). LoRA: ai-toolkit, musubi. Re-read full LICENSE at download.'),
 ('Z-Image (base) (Tongyi-MAI; Comfy-Org repackage) + qwen_3_4b TE + ae VAE', 'Keyframes A/B/C alt (LoRA base)', 'Apache-2.0', 'yes', S, 'no',
  f'HF Tongyi-MAI/Z-Image (rev 04cc4abb, apache-2.0) + Comfy-Org/z_image (rev 94d47a46, apache-2.0) checked {D}',
  'Released 27 Jan 2026. 6B: bf16 12.3 GB. Narrows plan row "Z-Image / Z-Anime" for Z-Image only. LoRA: ai-toolkit, musubi, diffusion-pipe, OneTrainer.'),
 ('Z-Anime (SeeSee21, community fine-tune of Z-Image)', 'Keyframes B/C alt', 'Apache-2.0 per card', 'to-verify', 'pending-verification', 'no',
  f'HF SeeSee21/Z-Anime card read via survey {D}', 'Community model: training-data provenance unknown. Do not download until checked.'),
 ('Animagine XL 4.0 / 4.0 Opt (cagliostrolab)', 'Keyframes B/C alt', 'CreativeML Open RAIL++-M', 'yes', S, 'no',
  f'HF cagliostrolab/animagine-xl-4.0 (rev 2b7c1b39, license openrail++) checked {D}', 'Jan/Feb 2025, no newer version. Narrows plan row Animagine XL 4.0.'),
 ('ERNIE-Image / -Turbo (baidu)', 'Keyframes alt', 'Apache-2.0', 'yes', S, 'no', f'HF baidu/ERNIE-Image card via survey {D}', 'Apr 2026, 8B. Not in round 1.'),
 ('MOSS-Image Base / SFT (OpenMOSS-Team)', 'Keyframes alt', 'Apache-2.0', 'yes', S, 'no', f'HF OpenMOSS-Team/MOSS-Image-SFT card via survey {D}', 'Oct 2026, ~5B. Not in round 1.'),
 ('LongCat-Image / -Edit (meituan-longcat)', 'Image edit alt', 'Apache-2.0', 'yes', S, 'no', f'HF meituan-longcat/LongCat-Image-Edit card via survey {D}', 'Dec 2025. Not in round 1.'),
 ('Ming-Image-0.2-Design (inclusionAI)', 'Keyframes alt', 'MIT', 'yes', S, 'no', f'HF inclusionAI/Ming-Image-0.2-Design card via survey {D}', 'Nov 2026; card validated on 80 GB GPU. Not in round 1.'),
 ('Qwen-Image-Flash (nvidia)', 'Keyframes A fast distill', 'NVIDIA Open Model Agreement', 'to-verify', 'pending-verification', 'no', f'HF nvidia/Qwen-Image-Flash card via survey {D}', 'Jul 2026, 4-step distill. Read agreement before any use.'),
 ('Krea 2 Raw / Turbo (+Kroma, Krea2OstrisEdit)', 'Keyframes alt', 'Krea 2 Community License: commercial only under US$1M revenue; derivative names must start with "Krea"', 'conditional', 'candidate-JAY-62 (conditional: owner decides)', 'no', f'krea.ai/krea-2-licensing + HF krea/Krea-2-Raw via survey {D}', 'Revenue cap US$1M.'),
 ('Wan2.2 I2V 14B high+low noise fp16 (Comfy-Org repackage) + umt5_xxl_fp16', 'Video I2V/FLF2V (full precision)', 'Apache-2.0', 'yes', S, 'no',
  f'HF Comfy-Org/Wan_2.2_ComfyUI_Repackaged (rev 5df3a4a3, apache-2.0) checked {D}', 'Same model as approved fp8 files, at fp16 (2 x 28.6 GB + TE 11.4 GB) for the precision test.'),
 ('Bernini-R (ByteDance; Comfy-Org repackage wan2.2_bernini_r_*)', 'Multi-character reference-to-video', 'Apache-2.0', 'yes', S, 'no',
  f'HF ByteDance/Bernini-R (rev bcede06d, apache-2.0) + Comfy-Org/Bernini-R (rev f7fd9812, apache-2.0) checked {D}',
  'Released 1 Jun 2026, Wan2.2-T2V-A14B base. fp16 2 x 28.6 GB / fp8 2 x 15.6 GB. Native ComfyUI since v0.25.0. Narrows plan row Wan VACE / Bernini-R.'),
 ('Wan2.2-Animate-2-14B (Wan-AI; Comfy-Org wan2.2_animate_14B)', 'Motion transfer', 'Apache-2.0', 'yes', S, 'no',
  f'HF Wan-AI/Wan2.2-Animate-2-14B + Comfy-Org/Wan_2.2_ComfyUI_Repackaged (rev 5df3a4a3, apache-2.0) checked {D}', 'Released 7 Aug 2026. bf16 34.6 GB. Native ComfyUI >= 0.36. Narrows plan row Wan2.2-Animate-2.'),
 ('Kandinsky 6.0 Pro / Lite video (kandinskylab)', 'Video alt (I2V, FLF2V)', 'MIT', 'yes', S, 'no', f'HF kandinskylab/Kandinsky-6.0-Pro-5s-Diffusers card via survey {D}', 'Released 6 Oct 2026; Pro 29B, Lite 3B. Needs custom node kandinsky6 (software install). No LoRA trainer yet.'),
 ('SCAIL-2 (zai-org)', 'Motion transfer, multi-character', 'MIT', 'yes', S, 'no', f'HF zai-org/SCAIL-2 card via survey {D}', 'Jun 2026. ComfyUI v2 support unconfirmed.'),
 ('LTX-2.5 (Lightricks)', 'Video alt', 'LTX-2.x Community Licence: paid licence at >= US$10M revenue; must disclose machine-generated content', 'conditional', 'approved-per-plan (conditional)', 'no',
  f'github.com/Lightricks/LTX-2 LICENSE-2_x via survey {D}', 'Also limits fine-tunes passed to large companies and using LTX to train other models.'),
 ('SeedVR2 3B / 7B / 7B-sharp (ByteDance-Seed; Comfy-Org repackage)', 'Video upscale', 'Apache-2.0', 'yes', S, 'no',
  f'HF ByteDance-Seed/SeedVR2-3B + Comfy-Org/SeedVR2 (rev a31b4bb0, apache-2.0) checked {D}', 'Native ComfyUI. 7B fp16 16.5 GB. Widens plan row SeedVR2 3B INT8.'),
 ('FlashVSR v1.1 / FlashVSR+ (OpenImagingLab)', 'Video upscale alt', 'Apache-2.0', 'yes', S, 'no', f'HF JunhaoZhuang/FlashVSR-v1.1, ruchangyao/FlashVSR_plus via survey {D}', 'Wan2.1-1.3B based. Community nodes only (software); FlashVSR+ Linux-only.'),
 ('Kandinsky 6.0 VSR 2.0 (kandinskylab)', 'Video upscale alt', 'MIT', 'yes', S, 'no', f'HF kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers via survey {D}', 'Custom node kandinsky6-sr (software install).'),
 ('RIFE 4.25 / 4.26 (+heavy, lite) (Comfy-Org frame_interpolation repackage)', 'Frame rate', 'MIT (Practical-RIFE)', 'yes', S, 'no',
  f'github.com/hzwer/Practical-RIFE (models MIT) + HF Comfy-Org/frame_interpolation (rev aa7009be) checked {D}', 'Native FrameInterpolationModelLoader. Comfy-Org repo licence tag is "other": re-read before download.'),
 ('FILM film_net_fp16 (Comfy-Org repackage)', 'Frame rate alt (large motion)', 'mit-and-apache-2.0 (repack tag); original weights no stated licence', 'to-verify', 'pending-verification', 'no',
  f'HF Comfy-Org/frame_interpolation via survey {D}', 'Use only the Comfy-Org repack, after reading its licence.'),
 ('LDF-VFI (onecat-ai)', 'Frame rate alt', 'Apache-2.0', 'yes', S, 'no', f'HF onecat-ai/LDF-VFI via survey {D}', 'Jan 2026, ~20 GB VRAM; no official ComfyUI node.'),
 ('Anima (circlestone-labs)', 'Image', 'CircleStone Labs Non-Commercial License v1.2', 'NO', 'EXCLUDED', 'never', f'HF circlestone-labs/Anima LICENSE via survey {D}', 'Non-commercial.'),
 ('MiniMax-H3-Image (+Pruna P-H3, Pika-H3-Flex)', 'Image/Video', 'excludes EU/UK/Korea/USA', 'NO', 'EXCLUDED', 'never', f'HF MiniMaxAI/MiniMax-H3-Image LICENSE via survey {D}', 'Same family as excluded MiniMax H3.'),
 ('HunyuanImage-3.0 / -Instruct', 'Image', 'excludes EU/UK/South Korea', 'NO', 'EXCLUDED', 'never', f'HF tencent/HunyuanImage-3.0 LICENSE via survey {D}', ''),
 ('Ideogram 4.0 (weights)', 'Image', 'Ideogram 4 Non-Commercial', 'NO', 'EXCLUDED', 'never', f'github.com/ideogram-oss/ideogram4 via survey {D}', ''),
 ('Fibo 2.0-dev (briaai)', 'Image', 'CC BY-NC 4.0', 'NO', 'EXCLUDED', 'never', f'HF briaai/Fibo-2.0-dev via survey {D}', ''),
 ('Nemotron-Labs-Image-30B-A3B', 'Image', 'NVIDIA non-commercial', 'NO', 'EXCLUDED', 'never', f'HF nvidia/Nemotron-Labs-Image-30B-A3B via survey {D}', ''),
 ('Apple FastFrames-L/S', 'Video', 'apple-amlr (research)', 'NO', 'EXCLUDED', 'never', f'HF card tag via survey {D}', ''),
 ('MAGI-2-preview (sand-ai)', 'Video', 'Apache-2.0', 'yes', 'not-practical (needs 8x Hopper)', 'no', f'HF sand-ai/MAGI-2-preview via survey {D}', ''),
 ('GMFSS Fortuna', 'Frame rate', 'research and personal use', 'NO', 'EXCLUDED', 'never', f'survey {D}', ''),
 ('VTinker', 'Frame rate', 'non-commercial on GitHub (MIT on HF; conflicting)', 'NO', 'EXCLUDED', 'never', f'survey {D}', ''),
]
ILL_NOTE = (f' | JAY-62 {D}: card metadata licence is fair-ai-public-license-1.0-sd (FAIPL). Outputs are not covered (images usable). '
            'But training a LoRA or merging = "modify": derivatives must be published openly under FAIPL, and the card says '
            '"You are prohibited from monetizing any close-sourced fine-tuned / merged model". A private character LoRA on this base '
            'is therefore not allowed. Owner to decide.')

raw = open(REG, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
text = raw.decode('utf-8-sig')
data = list(csv.reader(io.StringIO(text)))
hdr, body = data[0], data[1:]
names = {r[0] for r in body}
changed = 0
for r in body:
    if r[0].startswith('Illustrious') and 'JAY-62' not in r[7]:
        r[3] = 'conditional'; r[7] = r[7] + ILL_NOTE; changed += 1
added = 0
for r in rows:
    if r[0] not in names:
        body.append(list(r)); added += 1
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_jay62_{time.strftime("%Y%m%d_%H%M%S")}.csv')
out = io.StringIO(); w = csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n')
w.writerow(hdr); w.writerows(body)
open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print(f'added {added}, Illustrious rows annotated {changed}, total rows {len(body)}')
