"""JAY-62: anime-base rows from the owner's request on card 520f2e42 ("Search from Hugging face for latest and updated models").
Append-only, idempotent by model name. Backup first. Nothing removed."""
import csv, io, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
D = '2026-12-07'; S = 'candidate-JAY-62 (not approved; owner approves line-up)'
rows = [
 ('moss_image_sft_bf16 (Comfy-Org/MOSS-Image repack of OpenMOSS-Team/MOSS-Image-SFT)', 'Keyframes B/C (anime base, private LoRAs)', 'Apache-2.0', 'yes', S, 'no',
  f'HF OpenMOSS-Team/MOSS-Image-SFT (rev f972bd4b, apache-2.0, created 11 Oct 2026) + Comfy-Org/MOSS-Image (rev 2929efe3, apache-2.0) checked {D}',
  'Official OpenMOSS model, tech report arXiv 2610.23374. 10.2 GB bf16 / 5.4 GB int8. Native ComfyUI (0.46). LoRA training documented in the MOSS user guide.'),
 ('qwen3.5_9b_bf16 (Comfy-Org/MOSS-Image repack; Qwen/Qwen3.5-9B)', 'MOSS-Image text encoder', 'Apache-2.0', 'yes', S, 'no',
  f'HF Qwen/Qwen3.5-9B (rev c2022362, apache-2.0) + Comfy-Org/MOSS-Image (rev 2929efe3) checked {D}', 'Support file, 19.3 GB bf16.'),
 ('flux2-vae_small (Comfy-Org/MOSS-Image repack; black-forest-labs/FLUX.2-small-decoder)', 'MOSS-Image VAE', 'Apache-2.0', 'yes', S, 'no',
  f'HF black-forest-labs/FLUX.2-small-decoder (rev a3efc24f, apache-2.0) checked {D}',
  'The bundled MOSS VAE. Do NOT use flux2-vae.safetensors from the FLUX.2-dev family (licence "other").'),
 ('MOSS-Image-Anime-LoRA-ComfyUI (axiomofmind/Moss-image-anime-lora)', 'Anime style LoRA on MOSS-Image (optional)', 'Apache-2.0', 'yes', S, 'no',
  f'HF axiomofmind/Moss-image-anime-lora card (apache-2.0, 20 Oct 2026) checked {D}',
  'Community style LoRA, 79 training images not disclosed (provenance risk). 71 MB, SHA-256 6661f881... per card.'),
 ('moss-image-anime-turbo (Langzaigg)', 'Keyframes B/C alt', 'Apache-2.0 (per card)', 'yes', 'not-recommended (merges an NSFW LoRA at 0.7 and an undocumented community turbo)', 'no',
  f'HF Langzaigg/moss-image-anime-turbo card checked {D}', 'Adult-content bias and unclear merge provenance; not suitable for a brand channel.'),
 ('MOSS-Image LoRAs "NAI ... Curated" (JustInEchoes)', 'Image', 'no licence tag', 'NO', 'EXCLUDED', 'never', f'HF search {D}',
  'Names say trained on NovelAI outputs; no licence. Excluded.'),
 ('Anima derivatives (Anima-2.9B, Anima-RGBA, UltraReal_FineTune_Anima, AnimaYume, SilvermoonMix-Anima, Anima-Turbo GGUF ...)', 'Image', 'base circlestone-labs/Anima is non-commercial', 'NO', 'EXCLUDED', 'never',
  f'HF search {D}', 'A derivative cannot relicense a non-commercial base, even when tagged apache-2.0.'),
 ('Qwen-Image-2.1 anime fine-tunes (Qwen-Image-2.1-Anime-Fusal, Noct-Q-Anime ...)', 'Image', 'base excluded by plan 5.2', 'NO', 'EXCLUDED', 'never', f'HF search {D}', 'Plan 5.2 exclusion.'),
 ('Krea-2-Anime-tuned Raw / Turbo (ricecake)', 'Keyframes B/C alt', 'Krea 2 Community Licence (US$1M revenue cap)', 'conditional', 'candidate-JAY-62 (conditional: owner decides)', 'no',
  f'HF ricecake/Krea-2-Anime-tuned-Turbo (created 7 Nov 2026) via search {D}', 'Revenue cap; derivative names must start with "Krea".'),
]
raw = open(REG, 'rb').read(); text = raw.decode('utf-8-sig'); bom = raw.startswith(b'\xef\xbb\xbf')
data = list(csv.reader(io.StringIO(text))); hdr, body = data[0], data[1:]
names = {r[0] for r in body}; add = 0
for r in rows:
    if r[0] not in names: body.append(list(r)); add += 1
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_anime2_{time.strftime("%Y%m%d_%H%M%S")}.csv')
out = io.StringIO(); csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n').writerows([hdr] + body)
open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print(f'added {add}, rows {len(body)}')
