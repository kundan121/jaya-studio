# JAY-168 (12 Dec 2026, owner: "one GPU is almost idle"): render one Mosh v2c checkpoint on card 1 WHILE card 0 trains.
# ComfyUI on card 1 (port 8199) under card1_guard.py (100 C kill) and card1_pace.py (hold at 90 C, go at 82 C).
# Then identity and rim on card 1. No vision model: Ollama would need card 0. Existing files are not overwritten.
# Usage: powershell -File v2c_card1_test.ps1 -File LEmosh_edit2511_v2c-000006.safetensors -Epoch 6 -Until 01:36
param([string]$File, [int]$Epoch, [string]$Until = '')
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$L = 'D:\studio_media\logs\lora\v2c_card1_test.log'; $tools = 'D:\youtube_channel\pipeline\tools'
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
if (-not (Get-Process GPU-Z* -ErrorAction SilentlyContinue)) { Log 'GPU-Z not open: not starting'; exit 1 }
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','1','--port','8199','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt_c1','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8199.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8199.err.log'
Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList '-I',"$tools\card1_guard.py",$srv.Id,'D:\studio_media\logs\lora\card1_guard_v2c.jsonl','--limit','100'
$pa = @('-I',"$tools\card1_pace.py",$srv.Id,'D:\studio_media\logs\lora\card1_pace_v2c.jsonl'); if ($Until) { $pa += @('--until', $Until) }
Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList $pa
Log "epoch $Epoch start, server pid $($srv.Id)"
$ok = $false
for ($i = 0; $i -lt 60; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8199/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
Set-Location 'D:\youtube_channel\pipeline\lora'
if ($ok) { & $py -I kf_two_chars.py --port 8199 --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora $File --mtag "v2c$Epoch" 2>&1 | Out-File -Append -Encoding utf8 $L }
if ($srv.HasExited) { Log 'server ended early (guard or time limit)' }
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; Start-Sleep 5
$imgs = @(Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2c$($Epoch)_00001_.png")
if ($imgs.Count) {
  $env:CUDA_VISIBLE_DEVICES = '1'; $pv = 'D:\studio_media\tmp\kfqa\v2c_preview'
  & $mus -I ckpt_preview_rim.py --out "$pv\rim.jsonl" --zoom-dir "$pv\zoom" @($imgs | ForEach-Object { $_.FullName }) 2>&1 | Out-File -Append -Encoding utf8 $L
  & $py -I ckpt_preview_clip.py "$pv\rim.jsonl" "$pv\clip.jsonl" 2>&1 | Out-File -Append -Encoding utf8 $L
}
Log "epoch $Epoch done images=$($imgs.Count)"
