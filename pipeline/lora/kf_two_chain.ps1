# JAY-9 (11 Dec 2026): start the card-0 server (port 8196), render 4 two-character keyframe candidates (kf_two_chars.py), stop the server.
# Log: D:\studio_media\logs\lora\kf_two.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\kf_two.log'
$ErrorActionPreference = 'Continue'
Set-Location 'D:\youtube_channel\pipeline\lora'
"$(Get-Date -Format s) kf_two start" | Out-File -Append -Encoding utf8 $L
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
$srv.Id | Out-File -Encoding ascii 'D:\studio_media\logs\comfy_ckpt_8196.pid'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
"$(Get-Date -Format s) server pid $($srv.Id) up=$ok" | Out-File -Append -Encoding utf8 $L
if ($ok) { & $py -I kf_two_chars.py @args 2>&1 | Out-File -Append -Encoding utf8 $L }
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue
"$(Get-Date -Format s) kf_two done" | Out-File -Append -Encoding utf8 $L
