"""JAY-62: resumable download of model files listed in a round manifest, then sha256 check against the
Hugging Face LFS hash and a row in model_checksums.csv. Refuses any file whose register row is not commercial_use=yes.
usage: python.exe -I download_round.py <round_name>"""
import csv, hashlib, os, subprocess, sys, time
M = r'D:\studio_media\models'
REG = r'D:\youtube_channel\licence_register.csv'
CK = r'D:\youtube_channel\model_checksums.csv'
ROUNDS = {
 'r1': [
  # (repo, path in repo, dest subdir, register model name, expected sha256)
  ('Comfy-Org/frame_interpolation', 'frame_interpolation/rife_v4.26.safetensors', 'frame_interpolation', 'RIFE 4.25 / 4.26 (+heavy, lite) (Comfy-Org frame_interpolation repackage)', '151874592c877740e5db11522f4514df569eeafb0a0fcb2696f16e9e8d317c94'),
  ('Comfy-Org/frame_interpolation', 'frame_interpolation/rife_v4.25.safetensors', 'frame_interpolation', 'RIFE 4.25 / 4.26 (+heavy, lite) (Comfy-Org frame_interpolation repackage)', '1505884b9bdae956795430d2a70f7e2317b2abd8f130f8cfdb35a5759f909481'),
  ('Comfy-Org/z_image', 'split_files/vae/ae.safetensors', 'vae', 'ae.safetensors (FLUX.1-schnell VAE, used by Z-Image)', 'afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38'),
  ('Comfy-Org/z_image', 'split_files/text_encoders/qwen_3_4b.safetensors', 'text_encoders', 'Z-Image (base) (Tongyi-MAI; Comfy-Org repackage) + qwen_3_4b TE + ae VAE', '6c671498573ac2f7a5501502ccce8d2b08ea6ca2f661c458e708f36b36edfc5a'),
  ('Comfy-Org/z_image', 'split_files/diffusion_models/z_image_bf16.safetensors', 'diffusion_models', 'Z-Image (base) (Tongyi-MAI; Comfy-Org repackage) + qwen_3_4b TE + ae VAE', '996a67d3ff666946b1c25cbc16d1b1918b6cc0ac166309e23fe3b3d830263dee'),
  ('Comfy-Org/HiDream-O1-Image', 'checkpoints/hidream_o1_image_bf16.safetensors', 'checkpoints', 'HiDream-O1-Image (+Dev) (HiDream-ai; Comfy-Org repackage)', '0520134a47e5b2bacea25804b2a6021413eb95945344b5a953aa14170edff1aa'),
  ('Comfy-Org/Qwen-Image_ComfyUI', 'split_files/diffusion_models/qwen_image_2512_fp8_e4m3fn.safetensors', 'diffusion_models', 'qwen_image_2512 (Comfy-Org repackage; Qwen/Qwen-Image-2512)', '5dc80554d5d83390046a2f4a94ece06afb7700bf7b0aaf8bde9769793875876b'),
  ('Comfy-Org/Qwen-Image_ComfyUI', 'split_files/text_encoders/qwen_2.5_vl_7b.safetensors', 'text_encoders', 'qwen_2.5_vl_7b (bf16, Comfy-Org repackage)', 'cfafd739459bc86257397259f612a9aee88e5b98e85b5c0d0d1717e898b3463a'),
  ('Comfy-Org/Qwen-Image-Edit_ComfyUI', 'split_files/diffusion_models/qwen_image_edit_2511_bf16.safetensors', 'diffusion_models', 'qwen_image_edit_2511_bf16 (Comfy-Org repackage)', 'ae42d927b5fac4f278b9a894554c727e619727a63622976f2d95625be4bce08c'),
 ],
 'r2': [  # video round (owner freed space on D:, card 0efd026e, 7 Dec 2026). Bernini-R at fp8 to leave room for WSL2.
  ('Comfy-Org/Wan_2.2_ComfyUI_Repackaged', 'split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp16.safetensors', 'diffusion_models', 'Wan2.2 I2V 14B high+low noise fp16 (Comfy-Org repackage) + umt5_xxl_fp16', 'c21c21efa368d529a982a7d89dd11d86608b5937cae9a125d0ffe5491918a100'),
  ('Comfy-Org/Wan_2.2_ComfyUI_Repackaged', 'split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp16.safetensors', 'diffusion_models', 'Wan2.2 I2V 14B high+low noise fp16 (Comfy-Org repackage) + umt5_xxl_fp16', 'edb89340c8a6fbf1a70e76a839ae01eaf7d289f05ea1ebd6b1a3fc6f533826e9'),
  ('Comfy-Org/Wan_2.2_ComfyUI_Repackaged', 'split_files/text_encoders/umt5_xxl_fp16.safetensors', 'text_encoders', 'Wan2.2 I2V 14B high+low noise fp16 (Comfy-Org repackage) + umt5_xxl_fp16', '7b8850f1961e1cf8a77cca4c964a358d303f490833c6c087d0cff4b2f99db2af'),
  ('Comfy-Org/Bernini-R', 'diffusion_models/wan2.2_bernini_r_high_noise_fp8_scaled.safetensors', 'diffusion_models', 'Bernini-R (ByteDance; Comfy-Org repackage wan2.2_bernini_r_*)', '9ff3d7369da98f8eaf71045f7d0e99d5e344eea5e7dc934a930608786fe73f52'),
  ('Comfy-Org/Bernini-R', 'diffusion_models/wan2.2_bernini_r_low_noise_fp8_scaled.safetensors', 'diffusion_models', 'Bernini-R (ByteDance; Comfy-Org repackage wan2.2_bernini_r_*)', 'ce35c070f345c91abe43d6bf29b0eccb8687e4026fadc0e0a70a73c9afb7bbb3'),
  ('Comfy-Org/Wan-Animate-2', 'diffusion_models/wan_animate_2_bf16.safetensors', 'diffusion_models', 'Wan2.2-Animate-2-14B (Wan-AI; Comfy-Org wan2.2_animate_14B)', '642e906c7deaa27072a90ea433319b18f274da438ba75e350373467a0421f177'),
  ('Comfy-Org/Wan-Animate-2', 'clip_vision/clip_vision_h.safetensors', 'clip_vision', 'clip_vision_h (OpenCLIP ViT-H-14, Comfy-Org repackage)', '64a7ef761bfccbadbaa3da77366aac4185a6c58fa5de5f589b42a65bcc21f161'),
 ],
 'r3': [  # anime bases allowing private LoRAs (owner, card 0efd026e: replace Illustrious)
  ('SeeSee21/Z-Anime', 'diffusion_models/z-anime-base-bf16.safetensors', 'diffusion_models', 'z-anime-base-bf16 (SeeSee21/Z-Anime, diffusion_models/)', '3012b73377b234d47b932809a9ed596fb57fd57f901dd71c0ecb13d835463518'),
  ('cagliostrolab/animagine-xl-4.0', 'animagine-xl-4.0-opt.safetensors', 'checkpoints', 'animagine-xl-4.0-opt (cagliostrolab)', '6327eca98bfb6538dd7a4edce22484a1bbc57a8cff6b11d075d40da1afb847ac'),
 ],
 'r4': [  # newest anime base from the HF search (owner, card 520f2e42): official MOSS-Image-SFT + optional anime style LoRA
  ('Comfy-Org/MOSS-Image', 'diffusion_models/moss_image_sft_bf16.safetensors', 'diffusion_models', 'moss_image_sft_bf16 (Comfy-Org/MOSS-Image repack of OpenMOSS-Team/MOSS-Image-SFT)', 'f96738d8116d78b7316b57c663d8c98591ddafab7488f48e3099b7655e34ab6f'),
  ('Comfy-Org/MOSS-Image', 'text_encoders/qwen3.5_9b_bf16.safetensors', 'text_encoders', 'qwen3.5_9b_bf16 (Comfy-Org/MOSS-Image repack; Qwen/Qwen3.5-9B)', '7e6e9f08d598f829cb940e60ac0c698e1f1c27a47daffd7e598cd78c78b4cc53'),
  ('Comfy-Org/MOSS-Image', 'vae/flux2-vae_small.safetensors', 'vae', 'flux2-vae_small (Comfy-Org/MOSS-Image repack; black-forest-labs/FLUX.2-small-decoder)', 'd8d52ba036475f5fb07c8b435e176d3d97ebfa82f0d1a1c317f9cc1e25bd013b'),
  ('axiomofmind/Moss-image-anime-lora', 'MOSS-Image-Anime-LoRA-ComfyUI.safetensors', 'loras', 'MOSS-Image-Anime-LoRA-ComfyUI (axiomofmind/Moss-image-anime-lora)', '6661f88183757c7be9044578d3907335d6abe83a736995bd502b78db2c5b83cf'),
 ],
}
rnd = sys.argv[1]
reg = {r['model']: r for r in csv.DictReader(open(REG, encoding='utf-8-sig'))}
for repo, path, sub, regname, sha in ROUNDS[rnd]:
    row = reg.get(regname)
    if not row or row['commercial_use'] != 'yes':
        print(f'SKIP {path}: register row missing or not commercial_use=yes ({regname})', flush=True); continue
    dest = os.path.join(M, sub, os.path.basename(path)); os.makedirs(os.path.dirname(dest), exist_ok=True)
    done = dest + '.verified'
    if os.path.exists(done):
        print(f'ok (already verified) {dest}', flush=True); continue
    url = f'https://huggingface.co/{repo}/resolve/main/{path}'
    t0 = time.time()
    for attempt in range(5):
        r = subprocess.run(['curl.exe', '-sSL', '--fail', '-C', '-', '--retry', '5', '-o', dest + '.part', url])
        if r.returncode == 0: break
        print(f'curl rc={r.returncode} on {path}, retry {attempt+1}', flush=True); time.sleep(10)
    else:
        print(f'FAILED {path}', flush=True); continue
    h = hashlib.sha256()
    with open(dest + '.part', 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''): h.update(b)
    got = h.hexdigest()
    if got != sha:
        print(f'HASH MISMATCH {path}: got {got}; file left as .part, not used', flush=True); continue
    os.replace(dest + '.part', dest); open(done, 'w').write(got)
    size = os.path.getsize(dest)
    new = not os.path.exists(CK)
    with open(CK, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        w.writerow([dest, size, got, 'yes', f'HF {repo} (Hugging Face LFS oid via model_info API, fetched {time.strftime("%Y-%m-%d")})',
                    time.strftime('%Y-%m-%d'), regname, 'JAY-62'])
    print(f'ok {dest} {size/1e9:.2f} GB in {time.time()-t0:.0f}s sha256 verified', flush=True)
print('ROUND DONE', flush=True)
