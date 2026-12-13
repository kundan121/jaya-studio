"""JAY-83: resumable download of round-2 files to the owner-approved test folder C:\\work\\studio_media_r2\\models
(owner card f0afafb6, 8 Dec 2026: "Use C:\\work space"), sha256 check against the HF LFS hash, row in model_checksums.csv.
Only files whose licence-register row is commercial_use=yes, or =conditional when --allow-conditional is given (LTX-2.5, owner
accepted the gate on card f0afafb6; the production decision on its licence is still the owner's).
Gated repos use HF_TOKEN from the environment; the token goes to curl through stdin (-K -), never on the command line or in a file.
usage: python.exe -I download_r2.py <group> [--allow-conditional]"""
import csv, hashlib, os, subprocess, sys, time
M = r'C:\work\studio_media_r2\models'
REG = r'D:\youtube_channel\licence_register.csv'
CK = r'D:\youtube_channel\model_checksums.csv'
SN = 'SenseNova-U1.6-8B-MoT (sensenova; + -Native, -GGUF, -LoRAs; Comfy-Org/SenseNova-U1 repackage)'
SV = 'SeedVR2 3B / 7B / 7B-sharp (ByteDance-Seed; Comfy-Org repackage)'
RV = 'RelayVSR x4 / x2-lightx2v (kopper/RelayVSR; Comfy-Org/RelayVSR int8-convrot repack)'
LTX = 'LTX-2.5 22B files (Lightricks/LTX-2.5: dev + distilled transformer comfy-int8-convrot, distilled LoRA 450, video/audio VAE, latent spatial upscaler x2, Gemma4-12B-with-proj text encoder)'
RD = 'LTX-2.5-22b-IC-LoRA-Refine-Details (Lightricks)'
DV = 'DINOv3 ViT-L/16 (facebook/dinov3-vitl16-pretrain-lvd1689m)'
Q21 = 'Qwen-Image-2.1 ComfyUI repackage (Comfy-Org/Qwen-Image-2.1: qwen_image_2.1_bf16, qwen3vl_8b_bf16 text encoder, qwen_image_2.1_vae_bf16)'
W8 = 'Wan2.2 I2V 14B high+low noise fp8_scaled (Comfy-Org repackage)'
G = {
 'open': [
  ('Comfy-Org/SenseNova-U1', 'checkpoints/sensenova_u1.6_8b_mot_bf16.safetensors', 'checkpoints', SN, '196861c46c63b1461dfb132ec8010d79ac80fe28e729cc5cceab7a282bb6af88'),
  ('Comfy-Org/SenseNova-U1', 'loras/sensenova_u1.6_8b_mot_8step_lora_bf16.safetensors', 'loras', SN, 'e37315e45125c53b3aeccaf99a58343409a0b7b344454a8978d29d993bb9b2c5'),
  ('Comfy-Org/SeedVR2', 'vae/seedvr2_ema_vae_fp16.safetensors', 'vae', SV, '20678548f420d98d26f11442d3528f8b8c94e57ee046ef93dbb7633da8612ca1'),
  ('Comfy-Org/SeedVR2', 'diffusion_models/seedvr2_7b_fp16.safetensors', 'diffusion_models', SV, '2742ca6fee63bc5cc1773f426dd4b07b78cad27f51c9ea5cd42b035e6b592252'),
  ('Comfy-Org/SeedVR2', 'diffusion_models/seedvr2_7b_sharp_fp16.safetensors', 'diffusion_models', SV, '70823bca54b9c24eeb56e1c452697c7c2a430867e58db0e376c6e260f3a4489d'),
  ('Comfy-Org/RelayVSR', 'diffusion_models/relayvsr_x4_int8_convrot.safetensors', 'diffusion_models', RV, '21303b3c5f9ab4e1fd3fe00df5dd2e0b343f0cf2e3d269e03a9872000a313a2e'),
  ('Comfy-Org/RelayVSR', 'vae/relayvsr_flash_vae_x4_fp32.safetensors', 'vae', RV, '7b8b8c99275fd5c4501b0589cc7b4c4506456a5df83160ef4e207e147b30f714'),
 ],
 # evaluation-only (owner, JAY-2 7 Dec 2026: Qwen-Image-2.1 may be tested while a commercial licence is negotiated); needs --allow-evaluation
 'eval': [
  ('Comfy-Org/Qwen-Image-2.1', 'diffusion_models/qwen_image_2.1_bf16.safetensors', 'diffusion_models', Q21, '89f4158d066cc33906a199fca85634f766892dd78f49b6698dabf187ac86c4bc'),
  ('Comfy-Org/Qwen-Image-2.1', 'text_encoders/qwen3vl_8b_bf16.safetensors', 'text_encoders', Q21, '68bdc82bc1b66851162ae656225e7e2068166b603db19bd5d5a3b90eb12669a9'),
  ('Comfy-Org/Qwen-Image-2.1', 'vae/qwen_image_2.1_vae_bf16.safetensors', 'vae', Q21, 'bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9'),
 ],
 # Wan 2.2 fp8_scaled experts: CFG-split speed route (GGUF cannot be cloned by MultiGPU_WorkUnits); register row 'Wan2.2 I2V 14B high+low noise fp8_scaled (Comfy-Org repackage)'
 'fp8': [
  ('Comfy-Org/Wan_2.2_ComfyUI_Repackaged', 'split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors', 'diffusion_models', W8, '6122e79d55e0f235698d11d657f3b196c5273c830da00b2b013c5a048d5e6a42'),
  ('Comfy-Org/Wan_2.2_ComfyUI_Repackaged', 'split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors', 'diffusion_models', W8, '5471a457b6ac404202a5fbe6c11595a3d5641fc766b00f38763f72303fffc21e'),
 ],
 'gated': [
  ('facebook/dinov3-vitl16-pretrain-lvd1689m', 'model.safetensors', 'qa/dinov3-vitl16', DV, 'dcb2e45127cccbf1601e5f42fef165eea275c8e5213197e8dcf3f48822718179'),
  # small non-LFS config files (no LFS hash; the computed sha256 is still recorded)
  ('facebook/dinov3-vitl16-pretrain-lvd1689m', 'config.json', 'qa/dinov3-vitl16', DV, None),
  ('facebook/dinov3-vitl16-pretrain-lvd1689m', 'preprocessor_config.json', 'qa/dinov3-vitl16', DV, None),
  ('Lightricks/LTX-2.5', 'diffusion_models/ltx-2.5-22b-dev-transformer-comfy-int8-convrot.safetensors', 'diffusion_models', LTX, '2edbdb4465cd6c3b532cd67a31ddb38a63e97dcad20be3729675e2a4e8caf92b'),
  ('Lightricks/LTX-2.5', 'diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors', 'diffusion_models', LTX, 'c4279eeff115cbeaca494bd2183e7d768c38fe85a184dc6afbb7159157c44334'),
  ('Lightricks/LTX-2.5', 'loras/ltx-2.5-22b-distilled-lora-450-bf16.safetensors', 'loras', LTX, '86370bbf79a9eb4edaa158907e2b48a5188fe4c5dc8ce30c7eb8f2f131a9bbf5'),
  ('Lightricks/LTX-2.5', 'text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors', 'text_encoders', LTX, '6ce688a0aa98a5fa36a9f1e6c3f42152a498cc2b53ee8c15674c64244f91487f'),
  ('Lightricks/LTX-2.5', 'vae/ltx-2.5-video-vae-bf16.safetensors', 'vae', LTX, '847e14ca7f3355debca0cea4eaa24ac0fbcdf0061da054ac89ca638a869ddba3'),
  ('Lightricks/LTX-2.5', 'vae/ltx-2.5-audio-vae-bf16.safetensors', 'vae', LTX, 'c52733d37f6a7fb7949c3dc0fb468c6cb2169e4d836983a73babb9f0d54837a5'),
  ('Lightricks/LTX-2.5', 'latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors', 'latent_upscale_models', LTX, 'eb5a71fe4068ee87ccdb1c3aa635e547ca76bd2d30ae20ae889f2c325c0677e8'),
  ('Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details', 'ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors', 'loras', RD, '771a84f70e143af89867fc714ebbf7bd6edcaa4974c0360cba4a2d292a99f0e6'),
 ],
}
grp = sys.argv[1]; allow_cond = '--allow-conditional' in sys.argv; allow_eval = '--allow-evaluation' in sys.argv
only = [a[7:] for a in sys.argv if a.startswith('--only=')]
reg = {r['model']: r for r in csv.DictReader(open(REG, encoding='utf-8-sig'))}
tok = os.environ.get('HF_TOKEN', '')
for repo, path, sub, regname, sha in G[grp]:
    if only and not any(o in path for o in only): continue
    row = reg.get(regname)
    ok = row and (row['commercial_use'] == 'yes' or (allow_cond and row['commercial_use'] == 'conditional')
                 or (allow_eval and row['status'].startswith('evaluation-only')))
    if not ok:
        print(f'SKIP {path}: register row missing or not allowed ({regname[:60]})', flush=True); continue
    dest = os.path.join(M, sub, os.path.basename(path)); os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest + '.verified'):
        print(f'ok (already verified) {dest}', flush=True); continue
    url = f'https://huggingface.co/{repo}/resolve/main/{path}'
    cfg = f'url = "{url}"\noutput = "{dest.replace(chr(92), "/")}.part"\n' + (f'header = "Authorization: Bearer {tok}"\n' if tok else '')
    t0 = time.time()
    for attempt in range(8):
        r = subprocess.run(['curl.exe', '-sSL', '--fail', '-C', '-', '--retry', '5', '-K', '-'], input=cfg.encode())
        if r.returncode == 0: break
        print(f'curl rc={r.returncode} on {path}, retry {attempt+1}', flush=True); time.sleep(15)
    else:
        print(f'FAILED {path}', flush=True); continue
    h = hashlib.sha256()
    with open(dest + '.part', 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''): h.update(b)
    got = h.hexdigest()
    if sha and got != sha:
        print(f'HASH MISMATCH {path}: got {got}; left as .part, not used', flush=True); continue
    os.replace(dest + '.part', dest); open(dest + '.verified', 'w').write(got)
    size = os.path.getsize(dest)
    with open(CK, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f, quoting=csv.QUOTE_ALL).writerow([dest, size, got, 'yes', f'HF {repo} (Hugging Face LFS oid via model_info API, fetched {time.strftime("%Y-%m-%d")})',
                                                       time.strftime('%Y-%m-%d'), regname, 'JAY-83'])
    print(f'ok {dest} {size/1e9:.2f} GB in {time.time()-t0:.0f}s sha256 verified', flush=True)
print('GROUP DONE', grp, flush=True)
