# JAY-9 11 Dec: LTX-2.5 distilled v3_two_chars 1664x896 x 3 seeds from keyframe s700403 (--no-old round 4: Mosh check 4 measured PASS,
# body width +2 %), card 0 port 8197; every 16th frame; Continuity QA. Separate frames folder, scores file and prefix (nothing overwritten).
# Log: D:\studio_media\logs\lora\ltx_v3_k403.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\ltx_v3_k403.log'
$ff = 'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
$ErrorActionPreference = 'Continue'
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
"$(Get-Date -Format s) start" | Out-File -Append -Encoding utf8 $L
& .\start_r2.ps1 -Gpus '0' -Port 8197 | Out-File -Append -Encoding utf8 $L
$ok = $false
for ($i = 0; $i -lt 120; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8197/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
"$(Get-Date -Format s) server up=$ok" | Out-File -Append -Encoding utf8 $L
if ($ok) { & $py -I ltx_v3_newkf.py --full --kf s700403 --port 8197 --seeds '620201,620202,620203' 2>&1 | Out-File -Append -Encoding utf8 $L }
Stop-Process -Id (Get-Content 'D:\studio_media\logs\comfy_r2_8197.pid') -ErrorAction SilentlyContinue
"$(Get-Date -Format s) renders done, server stopped" | Out-File -Append -Encoding utf8 $L
$od = 'D:\studio_media\tmp\kfqa\vframes_k403\v3_two_chars'; New-Item -ItemType Directory -Force $od | Out-Null
Get-ChildItem 'D:\studio_media\output\r2_8197\jay9_v3kf\v3_two_chars\*_full_s700403_s*.mp4' | ForEach-Object {
  $seed = [regex]::Match($_.Name, '_s(62\d+)_').Groups[1].Value
  & $ff -v error -y -i $_.FullName -vf "select='not(mod(n\,16))'" -fps_mode vfr "$od\__tmp_${seed}_%03d.png"
  $k = 0; Get-ChildItem "$od\__tmp_${seed}_*.png" | Sort-Object Name | ForEach-Object { Move-Item $_.FullName ("$od\ltx25_distilled_full_k403_s${seed}_{0:d5}_.png" -f ($k * 16)) -Force; $k++ }
  "$(Get-Date -Format s) frames $seed $k" | Out-File -Append -Encoding utf8 $L
}
& python.exe -I score_images.py --root 'D:\studio_media\tmp\kfqa\vframes_k403' --glob 'v3*' --out 'D:\studio_media\logs\lora\v3k403_scores.jsonl' --prefix JAY9V3K403 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) QA done" | Out-File -Append -Encoding utf8 $L