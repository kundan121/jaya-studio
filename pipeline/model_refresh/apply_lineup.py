"""JAY-62: apply the owner's approval of the model line-up (card 520f2e42, answered 7 Dec 2026 15:32 UTC, option "approve").
1. licence_register.csv: status of the approved rows -> "approved-JAY-62 (owner card 520f2e42, 2026-12-07)" (backup first; no row removed).
2. writes pipeline/model_lineup.json: the approved model per job, with files, settings and the multi-GPU rule (owner option "both").
Anime B/C base is NOT set here: the owner asked for a fresh Hugging Face search (pending)."""
import csv, io, json, shutil, time
REG = r'D:\youtube_channel\licence_register.csv'
ST = 'approved-JAY-62 (owner card 520f2e42, 2026-12-07)'
APPROVE = [
 'qwen_image_edit_2511_bf16 (Comfy-Org repackage)', 'qwen_2.5_vl_7b (bf16, Comfy-Org repackage)',
 'HiDream-O1-Image (+Dev) (HiDream-ai; Comfy-Org repackage)', 'qwen_image_2512 (Comfy-Org repackage; Qwen/Qwen-Image-2512)',
 'Wan2.2 I2V 14B high+low noise fp16 (Comfy-Org repackage) + umt5_xxl_fp16', 'Bernini-R (ByteDance; Comfy-Org repackage wan2.2_bernini_r_*)',
 'Wan2.2-Animate-2-14B (Wan-AI; Comfy-Org wan2.2_animate_14B)', 'wan_animate_2_bf16 (Comfy-Org/Wan-Animate-2)',
 'clip_vision_h (OpenCLIP ViT-H-14, Comfy-Org repackage)', 'RIFE 4.25 / 4.26 (+heavy, lite) (Comfy-Org frame_interpolation repackage)',
]
raw = open(REG, 'rb').read(); text = raw.decode('utf-8-sig'); bom = raw.startswith(b'\xef\xbb\xbf')
data = list(csv.reader(io.StringIO(text))); hdr, body = data[0], data[1:]
done = []
for r in body:
    if r[0] in APPROVE and r[3] == 'yes':
        r[4] = ST; done.append(r[0])
missing = sorted(set(APPROVE) - set(done))
assert not missing, missing
shutil.copy2(REG, rf'D:\studio_media\tmp\licence_register.before_lineup_{time.strftime("%Y%m%d_%H%M%S")}.csv')
out = io.StringIO(); csv.writer(out, lineterminator='\r\n' if '\r\n' in text else '\n').writerows([hdr] + body)
open(REG, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.getvalue().encode('utf-8'))
print('approved rows:', len(done))

lineup = {
 'source': 'JAY-62 model-refresh document; owner approval card 520f2e42 (2026-12-07). Change only with owner approval.',
 'keyframes_channel_A': {'model': 'Qwen-Image-Edit-2511', 'final': {'unet': 'qwen_image_edit_2511_bf16.safetensors', 'clip': 'qwen_2.5_vl_7b.safetensors',
                          'clip_device': 'gpu:1', 'vae_device': 'gpu:1'},
                          'draft': {'unet': 'qwen_image_edit_2511_fp8mixed.safetensors', 'clip': 'qwen_2.5_vl_7b_fp8_scaled.safetensors'},
                          'settings': {'steps': 40, 'cfg': 4.0, 'shift': 3.1, 'cfgnorm': True, 'refs': 'approved model-sheet views'},
                          'rule': 'render >= 2 seeds per edit and let Continuity QA pick'},
 'keyframes_hollis_full_body_alt': {'model': 'HiDream-O1-Image', 'ckpt': 'hidream_o1_image_bf16.safetensors',
                                    'settings': {'steps': 40, 'cfg': 5.0, 'sampler': 'dpmpp_2m_sde_gpu', 'noise_scale': 8.0},
                                    'rule': 'Hollis only; fails Mosh hoodie colour'},
 'images_prompt_only': {'model': 'Qwen-Image-2512', 'unet': 'qwen_image_2512_fp8_e4m3fn.safetensors', 'clip': 'qwen_2.5_vl_7b.safetensors',
                        'settings': {'steps': 50, 'cfg': 4.0}, 'rule': 'backgrounds/props only, never a lead character'},
 'i2v_and_flf2v': {'model': 'Wan 2.2 I2V A14B', 'high': 'wan2.2_i2v_high_noise_14B_fp16.safetensors', 'low': 'wan2.2_i2v_low_noise_14B_fp16.safetensors',
                   'clip': 'umt5_xxl_fp16.safetensors', 'vae': 'wan_2.1_vae.safetensors', 'clip_device': 'gpu:1', 'vae_device': 'gpu:1',
                   'settings': {'steps': 20, 'split': 10, 'cfg': 3.5, 'shift': 8.0}},
 'two_characters_video': {'method': 'Qwen-Edit two-character keyframe (both sheets as refs) -> Wan 2.2 I2V', 'fallback': 'Bernini-R fp8 (wan2.2_bernini_r_*_fp8_scaled)'},
 'motion_transfer': {'model': 'Wan2.2-Animate-2', 'unet': 'wan_animate_2_bf16.safetensors', 'clip_vision': 'clip_vision_h.safetensors',
                     'settings': {'steps': 20, 'cfg': 1.0, 'shift': 5.0}, 'rule': 'letterbox the reference sheet to the output frame'},
 'frame_interpolation': {'model': 'RIFE 4.26', 'file': 'rife_v4.26.safetensors', 'node': 'FrameInterpolate', 'multiplier': 2},
 'keyframes_channels_BC_anime': {'status': 'pending: owner asked for a fresh Hugging Face search (card 520f2e42); Illustrious is out (private LoRAs)'},
 'multi_gpu': {'batches': 'one take per card: start_servers.ps1 (8188 = card 0, 8189 = card 1)',
               'single_urgent_shot': 'CFG split on the dual server: start_dual.ps1 (8190) + MultiGPU_WorkUnits',
               'never': ['SelectModelDevice with Qwen-Image (black image)', 'sage attention with Z-Image / Z-Anime (black image)']},
}
json.dump(lineup, open(r'D:\youtube_channel\pipeline\model_lineup.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote pipeline/model_lineup.json')
