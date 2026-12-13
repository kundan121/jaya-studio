"""JAY-62: anime-base rows after the owner's Illustrious decision (card 0efd026e: LoRAs must stay private). Append-only,
idempotent by model name; updates the existing Z-Anime row (to-verify -> yes with the provenance caveat). Nothing removed."""
import csv, io, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
D = '2026-12-07'; S = 'candidate-JAY-62 (not approved; owner approves line-up)'
rows = [
 ('z-anime-base-bf16 (SeeSee21/Z-Anime, diffusion_models/)', 'Keyframes B/C (anime base, private LoRAs)', 'Apache-2.0', 'yes', S, 'no',
  f'HF SeeSee21/Z-Anime (rev 5ae02cc5, license apache-2.0) + maintainer statement on commercial use (discussions/10) checked {D}',
  'Full fine-tune of Z-Image (Apache-2.0), first commit 25 Apr 2026. Private LoRAs allowed (Apache: obligations only on distribution). '
  'RISK: training-image sources not disclosed (15K images). Uses Z-Image qwen_3_4b TE + ae VAE.'),
 ('animagine-xl-4.0-opt (cagliostrolab)', 'Keyframes B/C (anime base, private LoRAs)', 'CreativeML Open RAIL++-M', 'yes', S, 'no',
  f'HF cagliostrolab/animagine-xl-4.0 (rev 2b7c1b39, openrail++) + SDXL LICENSE.md checked {D}',
  'Retrained from SDXL 1.0, no Illustrious/FAIPL lineage. Use restrictions (para 5) bind our own use; pass-on duties only if we distribute. Private LoRAs allowed.'),
 ('Kirazuri (ERNIE) v0.1 (motimalu/kirazuri-ernie)', 'Keyframes B/C alt', 'Apache-2.0', 'yes', S, 'no',
  f'HF motimalu/kirazuri-ernie (rev 3503b675, apache-2.0) via survey {D}', 'Early v0.1; partly booru data; needs Ministral-3B TE + flux2 VAE (VAE licence not checked). Not in test.'),
 ('NetaYume Lumina / Neta Lumina', 'Keyframes B/C alt', 'Apache-2.0 tag; a fork carries FAIPL-1.0-SD; no licence text', 'to-verify', 'pending-verification', 'no',
  f'HF neta-art/Neta-Lumina, duongve/NetaYume-Lumina-Image-2.0 via survey {D}', 'Uses Gemma-2-2B TE (Gemma terms). Do not use until neta-art confirms Apache-2.0 in writing.'),
 ('QWEN-Anime (SeeSee21)', 'Keyframes B/C alt', 'Apache-2.0', 'yes', 'not-practical (20B, ~41 GB bf16)', 'no', f'HF SeeSee21/QWEN-Anime via survey {D}', 'Built on Qwen-Image-Edit-2511.'),
 ('SeeMoss-Genesis (SeeSee21)', 'Keyframes B/C alt', 'Apache-2.0', 'yes', S, 'no', f'HF SeeSee21/SeeMoss-Genesis via survey {D}', 'Preview only; MOSS-Image base.'),
 ('See-Krea2-Genesis (SeeSee21)', 'Keyframes B/C alt', 'Krea 2 Community Licence (revenue threshold)', 'conditional', 'candidate-JAY-62 (conditional: owner decides)', 'no', f'survey {D}', 'Revenue cap.'),
 ('Kohaku-XL-Zeta (KBlueLeaf)', 'Image', 'fair-ai-public-license-1.0-sd', 'NO', 'EXCLUDED', 'never', f'HF KBlueLeaf/Kohaku-XL-Zeta via survey {D}', 'FAIPL: derivatives must be published (owner: LoRAs stay private).'),
 ('AniSee (SeeSee21)', 'Image', 'circlestone-labs-non-commercial', 'NO', 'EXCLUDED', 'never', f'survey {D}', 'Anima-based, non-commercial.'),
]
raw = open(REG, 'rb').read(); text = raw.decode('utf-8-sig'); bom = raw.startswith(b'\xef\xbb\xbf')
data = list(csv.reader(io.StringIO(text))); hdr, body = data[0], data[1:]
names = {r[0] for r in body}; upd = 0
for r in body:
    if r[0].startswith('Z-Anime (SeeSee21') and r[3] == 'to-verify':
        r[3] = 'yes'; r[4] = S; r[7] = (r[7] + f' | {D}: licence Apache-2.0 confirmed (card + maintainer). Training-data provenance still undisclosed (risk). File row: z-anime-base-bf16.').strip(); upd += 1
add = 0
for r in rows:
    if r[0] not in names: body.append(list(r)); add += 1
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_anime_{time.strftime("%Y%m%d_%H%M%S")}.csv')
out = io.StringIO(); csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n').writerows([hdr] + body)
open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print(f'added {add}, updated {upd}, rows {len(body)}')
