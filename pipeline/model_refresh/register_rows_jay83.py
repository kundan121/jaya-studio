"""JAY-83: add round-2 candidates and the owner-flagged exclusions to licence_register.csv.
Append only, idempotent by model name. No row is changed or removed. Backup copy goes to D:\\studio_media\\tmp first."""
import csv, io, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
D = '2026-12-08'
S = 'candidate-JAY-83 (not approved; owner approves line-up)'
X = 'EXCLUDED'
rows = [
 # model, function, licence, commercial_use, status, downloaded, source_of_truth, notes
 ('SenseNova-U1.6-8B-MoT (sensenova; + -Native, -GGUF, -LoRAs; Comfy-Org/SenseNova-U1 repackage)',
  'Unified image generate + edit (keyframes A, backgrounds/props, two-character stills)', 'Apache-2.0', 'yes', S, 'no',
  f'HF sensenova/SenseNova-U1.6-8B-MoT (rev e90ed88a, apache-2.0, LICENSE file read) + -Native (rev 9b9c8ff5) + -LoRAs (rev 2b75cdcd) + Comfy-Org/SenseNova-U1 (rev 1945bcc8, apache-2.0) checked {D}',
  'Official; created 16 Nov 2026, updated 27 Nov 2026. Not gated. ~18B params MoT. Comfy files: bf16 35.1 GB, int8-convrot 17.6 GB, 8-step LoRA 0.8 GB. '
  'Native ComfyUI >= 0.46.0 (nodes_sensenova.py present). Card: balanced mode 24 GB VRAM + 64 GB RAM; weaker with several reference images. No official LoRA trainer named on the card.'),
 ('LTX-2.5 22B files (Lightricks/LTX-2.5: dev + distilled transformer comfy-int8-convrot, distilled LoRA 450, video/audio VAE, latent spatial upscaler x2, Gemma4-12B-with-proj text encoder)',
  'Video I2V / FLF2V / two-character / V2V (with audio)',
  'LTX-2.x Community License Agreement (5 Jan 2026): free incl. commercial for entities under US$10M annual revenue (group-wide); paid licence at or above; Attachment A use restrictions; must comply with EU AI Act / California AI Transparency Act; licensor may restrict use remotely; fine-tunes passed to third parties carry the licence',
  'conditional', 'candidate-JAY-83 (conditional: owner decides on revenue-capped licence)', 'no',
  f'HF Lightricks/LTX-2.5 (rev 69ecadd4, license other, gated auto) + github.com/Lightricks/LTX-2 LICENSE-2_x read {D}',
  'Official; created 23 Jul 2026, updated 26 Nov 2026. GATED: needs a logged-in HF account that accepted the terms + read token. '
  'Text encoder is a Gemma-4-12B derivative shipped inside the LTX repo (Gemma terms to verify before use). Rules: frames 8n+1, width/height divisible by 32. Trainer: LTX-2 Trainer (dev transformer). '
  'Native ComfyUI nodes present (nodes_lt*.py). Supersedes nothing; plan row 14 and survey row stay.'),
 ('LTX-2.5-22b-IC-LoRA-Refine-Details (Lightricks)', 'Video detail refine / upscale (final pass)',
  'LTX-2.x Community License Agreement (same as LTX-2.5)', 'conditional', 'candidate-JAY-83 (conditional: owner decides on revenue-capped licence)', 'no',
  f'HF Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details (rev 92ff7368, license other, gated auto) checked {D}',
  'Official; created 27 Sep 2026, updated 26 Nov 2026. 1.31 GB. Needs the LTX-2.5 distilled model + Gemma TE + VAE. '
  'Tiled path uses LTXVTiledFusionSampler / LTXICLoRALoaderModelOnly from the ComfyUI-LTXVideo custom node pack (not native): install needs owner approval.'),
 ('ComfyUI-LTXVideo custom nodes (Lightricks, GitHub)', 'Software: LTX tiled fusion sampler + IC-LoRA loader',
  'LTX-2 Community License Agreement (repo LICENSE)', 'conditional', 'pending-owner-install-approval (JAY-83)', 'no',
  f'github.com/Lightricks/ComfyUI-LTXVideo LICENSE read {D} (pushed 12 Nov 2026)', 'Software not weights. Not installed. Only needed for the Refine-Details tiled upscale test.'),
 ('DINOv3 ViT-L/16 (facebook/dinov3-vitl16-pretrain-lvd1689m)', 'Continuity QA identity metric (check 3), candidate to replace/compare with CLIP ViT-L-14',
  'DINOv3 License (Meta): royalty-free, no non-commercial clause; trade controls/ITAR; no reverse engineering; California law; redistribution must include the licence',
  'yes', S, 'no',
  f'HF facebook/dinov3-vitl16-pretrain-lvd1689m (rev ea8dc286, license other, gated manual) LICENSE.md read {D}',
  'Official Meta; Aug 2025. GATED (manual review by Meta): owner account must request access. 1.21 GB. Analysis use only; never redistributed.'),
 ('RelayVSR x4 / x2-lightx2v (kopper/RelayVSR; Comfy-Org/RelayVSR int8-convrot repack)', 'Video upscale (alt to SeedVR2)', 'Apache-2.0', 'yes', S, 'no',
  f'HF kopper/RelayVSR (apache-2.0) + Comfy-Org/RelayVSR (rev 202c35eb, apache-2.0) checked {D} (JAY-83 survey)',
  'Research release, created 3 Oct 2026, updated 13 Nov 2026. Wan2.2-TI2V-5B-derived reference generator + light VSR net. Comfy int8 5.2 GB + VAE 0.13 GB. Native ComfyUI >= 0.45. No benchmark numbers on the card.'),
 ('banyenbkk/H3_Image_Reference_Fidelity', 'Image LoRA', 'personal licence: excludes EU/UK/USA/South Korea, US$1M revenue cap', 'NO', X, 'never',
  f'JAY-83 owner/CEO review of the model card {D}', 'Personal LoRA on MiniMax-H3-Image (base family excluded by plan 5.2); trained on 50 real adults from video footage, no consent stated.'),
 ('GensPI/Vidu-S3', 'Avatar / lip-sync / video edit', 'excludes EU/UK/USA/Korea, US$1M revenue cap', 'NO', X, 'never',
  f'JAY-83 owner/CEO review of the model card {D}', 'Not general I2V; 821 GB multi-GPU; namespace not clearly Shengshu official.'),
 ('OliviaRossi/Minimax-H3-...-Erosmax-...-TurboFusion', 'Image merge', 'none (no LICENSE file; component licences unknown)', 'NO', X, 'never',
  f'JAY-83 owner/CEO review of the model card {D}', 'Personal merge of adult-oriented components on MiniMax H3 (excluded by plan 5.2). Not suitable for a brand channel.'),
 ('BiRefNet-V2 (ZhengPeng7; Comfy-Org/BiRefNet-v2 cod/dis5k/hrsod/lite)', 'Background cut-out (matting)', 'MIT + DINOv3 License (backbone)', 'to-verify',
  'not-yet (academic-benchmark weights only; keep BiRefNet v1)', 'no',
  f'JAY-83 owner/CEO review + HF Comfy-Org/BiRefNet-v2 (rev e24ccf50, license other, created 5 Dec 2026) checked {D}',
  'Authors say v1 remains the one for applications. Re-check when V2 general-use weights ship.'),
]
raw = open(REG, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
text = raw.decode('utf-8-sig')
data = list(csv.reader(io.StringIO(text)))
hdr, body = data[0], data[1:]
names = {r[0] for r in body}
added = [r for r in rows if r[0] not in names]
if added:
    shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_jay83_{time.strftime("%Y%m%d_%H%M%S")}.csv')
    body += [list(r) for r in added]
    out = io.StringIO(); w = csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n')
    w.writerow(hdr); w.writerows(body)
    open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print(f'added {len(added)}, total rows {len(body)}')
