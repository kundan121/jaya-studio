# JAY-83: runs after the Wan Q8 batch on server 8193 (no sage). Sequential, one server, so RAM stays low.
# 1) Q8 LoRA mechanical check  2) Qwen-Image-2.1 EVAL image tests (once its 3 files are verified)
# 3) restart 8193 WITH sage, run Wan Q8 sage and CFG-split+sage on the v1 shot.
param([int]$WaitPid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
if ($WaitPid) { while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
"$(Get-Date -Format s) chain start" | Out-File -Append "$L\r2_chain.log"
& $py -I -X utf8 "$mr\q8_lora_check.py" --port 8193 *>> "$L\r2_chain.log"
$need = 'diffusion_models\qwen_image_2.1_bf16.safetensors','text_encoders\qwen3vl_8b_bf16.safetensors','vae\qwen_image_2.1_vae_bf16.safetensors'
$deadline = (Get-Date).AddHours(3)
while ((Get-Date) -lt $deadline -and ($need | Where-Object { -not (Test-Path "C:\work\studio_media_r2\models\$_.verified") })) { Start-Sleep 60 }
if (-not ($need | Where-Object { -not (Test-Path "C:\work\studio_media_r2\models\$_.verified") })) {
  & $py -I -X utf8 "$mr\image_tests_r2.py" --port 8193 --only qwen_image_21_bf16_EVAL *>> "$L\r2_img_8193_qwen21.log"
} else { "$(Get-Date -Format s) Qwen-Image-2.1 files not verified in time; skipped" | Out-File -Append "$L\r2_chain.log" }
# restart 8193 with sage (this server is ours: started by start_r2.ps1 for JAY-83)
$id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8193.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8193\b') { taskkill /F /T /PID $id | Out-Null }
Start-Sleep 10
& "$mr\start_r2.ps1" -Gpus '0,1' -Port 8193 *>> "$L\r2_chain.log"
for ($i = 0; $i -lt 100; $i++) { try { $null = Invoke-RestMethod http://127.0.0.1:8193/system_stats -TimeoutSec 2; break } catch { Start-Sleep 3 } }
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_q8_sage_720p,wan22_q8_cfgsplit_sage_720p *>> "$L\r2_vid_8193_q8_sage.log"
"$(Get-Date -Format s) chain done" | Out-File -Append "$L\r2_chain.log"
