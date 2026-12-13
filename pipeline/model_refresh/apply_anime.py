"""JAY-62: apply the owner's anime-base answer (card b421b402, answered 7 Dec 2026 16:57 UTC):
anime_base = "moss" (train LoRAs on MOSS-Image-Base, render on MOSS-Image-SFT); style_aids = "no" (official bases only).
1. licence_register.csv: status of the MOSS rows -> approved; community anime aids -> not for production. Backup first; no row removed.
2. pipeline/model_lineup.json: keyframes_channels_BC_anime set."""
import csv, io, json, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
OK = 'approved-JAY-62 (owner card b421b402, 2026-12-07: B/C anime base)'
NO = 'not-for-production (owner card b421b402, 2026-12-07: official bases only; files kept until the owner approves removal)'
SET = {
 'MOSS-Image Base / SFT (OpenMOSS-Team)': OK,
 'moss_image_sft_bf16 (Comfy-Org/MOSS-Image repack of OpenMOSS-Team/MOSS-Image-SFT)': OK,
 'qwen3.5_9b_bf16 (Comfy-Org/MOSS-Image repack; Qwen/Qwen3.5-9B)': OK,
 'flux2-vae_small (Comfy-Org/MOSS-Image repack; black-forest-labs/FLUX.2-small-decoder)': OK,
 'MOSS-Image-Anime-LoRA-ComfyUI (axiomofmind/Moss-image-anime-lora)': NO,
 'Z-Anime (SeeSee21, community fine-tune of Z-Image)': NO,
 'z-anime-base-bf16 (SeeSee21/Z-Anime, diffusion_models/)': NO,
}
raw = open(REG, 'rb').read(); text = raw.decode('utf-8-sig'); bom = raw.startswith(b'\xef\xbb\xbf')
data = list(csv.reader(io.StringIO(text))); hdr, body = data[0], data[1:]
done = []
for r in body:
    if r[0] in SET:
        assert SET[r[0]] == NO or r[3] == 'yes', r[0]
        r[4] = SET[r[0]]; done.append(r[0])
missing = sorted(set(SET) - set(done)); assert not missing, missing
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_anime_{time.strftime("%Y%m%d_%H%M%S")}.csv')
out = io.StringIO(); csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n').writerows([hdr] + body)
open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print('rows updated:', len(done))

p = r'D:\youtube_channel\pipeline\model_lineup.json'
j = json.load(open(p, encoding='utf-8'))
j['keyframes_channels_BC_anime'] = {
 'model': 'MOSS-Image (OpenMOSS, Apache-2.0)', 'approved': 'owner card b421b402, 2026-12-07',
 'render': {'unet': 'moss_image_sft_bf16.safetensors', 'clip': 'qwen3.5_9b_bf16.safetensors (CLIPLoader type moss_image)',
            'vae': 'flux2-vae_small.safetensors', 'latent': 'EmptyFlux2LatentImage'},
 'settings': {'steps': 40, 'cfg': 2.5, 'sampler': 'er_sde', 'scheduler': 'simple',
              'skip_layer_guidance': 'SkipLayerGuidanceDiTSimple single_layers 22, start 0, end 0.5'},
 'lora_training': 'character LoRAs on MOSS-Image-Base (text encoder frozen; ai-toolkit or diffusion-pipe); Base downloaded when training starts',
 'rule': 'official bases only: no community style LoRAs or Z-Anime in published shots; LoRAs stay private',
 'backup': 'Z-Image (base)',
 'never': ['sage attention (black image)', 'flux2-vae.safetensors (FLUX.2-dev licence)'],
}
json.dump(j, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote pipeline/model_lineup.json')
