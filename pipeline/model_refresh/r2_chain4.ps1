# JAY-83 chain 4 (8 Dec 2026): after the power cut, the resumed LTX-2.5 dev transformer and Wan fp8 low-noise .part files failed sha256
# (set aside as *.part.bad_powercut_20261208, re-downloading from scratch). The resume chain therefore skips the fp8 split and chain3 stops early.
# This waits for the resume chain and all downloads, then runs: fp8 + sage + CFG split (on a sage server), then chain3 (LTX-2.5 + Refine-Details, no sage).
param([int[]]$WaitPids = @())
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
$M = 'C:\work\studio_media_r2\models'
foreach ($w in $WaitPids) { while (Get-Process -Id $w -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
"$(Get-Date -Format s) chain4 start" | Out-File -Append "$L\r2_chain.log"

function Restart-R2([switch]$NoSage) {
  $id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8193.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
  if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8193\b') { taskkill /F /T /PID $id | Out-Null }
  Start-Sleep 10
  if ($NoSage) { & "$mr\start_r2.ps1" -Gpus '0,1' -Port 8193 -NoSage *>> "$L\r2_chain.log" } else { & "$mr\start_r2.ps1" -Gpus '0,1' -Port 8193 *>> "$L\r2_chain.log" }
  for ($i = 0; $i -lt 100; $i++) { try { $null = Invoke-RestMethod http://127.0.0.1:8193/system_stats -TimeoutSec 2; break } catch { Start-Sleep 3 } }
}

# fp8 split, unless a successful take already exists
$done = Select-String -Path "$L\takes.jsonl" -Pattern '"model": "wan22_fp8_cfgsplit_sage_720p".*"status": "success"' -Quiet
if (-not $done -and (Test-Path "$M\diffusion_models\wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors.verified")) {
  $id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8193.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
  if (-not ($p -and $p.CommandLine -match 'sage')) { Restart-R2 }
  "$(Get-Date -Format s) chain4: fp8 split" | Out-File -Append "$L\r2_chain.log"
  & $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_fp8_cfgsplit_sage_720p *>> "$L\r2_vid_8193_fp8split.log"
}
# LTX-2.5, unless chain3 already completed its runs
if (-not (Select-String -Path "$L\r2_chain.log" -Pattern 'chain3 done' -Quiet)) { & "$mr\r2_chain3.ps1" }
"$(Get-Date -Format s) chain4 done" | Out-File -Append "$L\r2_chain.log"
