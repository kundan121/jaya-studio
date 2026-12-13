# JAY-83 chain 3: LTX-2.5 video (A2) and Refine-Details upscale (A3), after chain 2 and the gated download finish.
# 1) If chain 2 ran the fp8 CFG-split before the fp8 files were verified, rerun it (sage server still up).
# 2) Restart our 8193 server WITHOUT sage, so LTX is compared like-for-like with the no-sage Wan baselines.
# 3) LTX-2.5 distilled / dev / dev+CFG split on v1-v3, then Refine-Details FullHD and 4K.
param([int]$WaitChainPid = 0, [int]$WaitDlPid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
$M = 'C:\work\studio_media_r2\models'
foreach ($w in @($WaitChainPid, $WaitDlPid)) { if ($w) { while (Get-Process -Id $w -ErrorAction SilentlyContinue) { Start-Sleep 30 } } }
"$(Get-Date -Format s) chain3 start" | Out-File -Append "$L\r2_chain.log"

# 1) fp8 split rerun guard
$c2 = Select-String -Path "$L\r2_chain.log" -Pattern '^(\S+) chain2 start' | Select-Object -Last 1
$fp8 = 'diffusion_models\wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors', 'diffusion_models\wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors'
$fp8ok = -not ($fp8 | Where-Object { -not (Test-Path "$M\$_.verified") })
if ($c2 -and $fp8ok) {
  $t2 = [datetime]$c2.Matches[0].Groups[1].Value
  $late = $fp8 | Where-Object { (Get-Item "$M\$_.verified").LastWriteTime -gt $t2 }
  if ($late) {
    "$(Get-Date -Format s) fp8 files verified after chain2 started: rerunning fp8 split" | Out-File -Append "$L\r2_chain.log"
    & $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_fp8_cfgsplit_sage_720p *>> "$L\r2_vid_8193_fp8split.log"
  }
}

# LTX files present?
$ltx = 'diffusion_models\ltx-2.5-22b-dev-transformer-comfy-int8-convrot.safetensors', 'diffusion_models\ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors',
       'loras\ltx-2.5-22b-distilled-lora-450-bf16.safetensors', 'text_encoders\gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors',
       'vae\ltx-2.5-video-vae-bf16.safetensors', 'vae\ltx-2.5-audio-vae-bf16.safetensors',
       'latent_upscale_models\ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors', 'loras\ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors'
$miss = $ltx | Where-Object { -not (Test-Path "$M\$_.verified") }
if ($miss) { "$(Get-Date -Format s) chain3 stop: LTX files not verified: $($miss -join ', ')" | Out-File -Append "$L\r2_chain.log"; exit 1 }

# 2) restart 8193 without sage (our server, started by start_r2.ps1 for JAY-83)
$id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8193.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8193\b') { taskkill /F /T /PID $id | Out-Null }
Start-Sleep 10
& "$mr\start_r2.ps1" -Gpus '0,1' -Port 8193 -NoSage *>> "$L\r2_chain.log"
for ($i = 0; $i -lt 100; $i++) { try { $null = Invoke-RestMethod http://127.0.0.1:8193/system_stats -TimeoutSec 2; break } catch { Start-Sleep 3 } }

# 3) LTX-2.5 video, then Refine-Details upscale
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only ltx25_distilled,ltx25_dev,ltx25_dev_cfgsplit *>> "$L\r2_vid_8193_ltx25.log"
& $py -I -X utf8 "$mr\upscale_tests_r2.py" --port 8193 --only ltx25_refine_fullhd,ltx25_refine_4k *>> "$L\r2_up_8193_ltx25.log"
"$(Get-Date -Format s) chain3 done" | Out-File -Append "$L\r2_chain.log"
