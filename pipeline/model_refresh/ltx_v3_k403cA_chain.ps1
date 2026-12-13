# JAY-231 / JAY-9, 13 Dec 2026: LTX-2.5 distilled v3_two_chars 1664x896 x 3 seeds from the APPROVED hallway keyframe
# s700403 Mosh control A (Art Director, JAY-231 comment 52c4bd33). Same prompt/seeds/settings as ltx_v3_k403_chain.ps1 (11 Dec)
# so the result compares directly. Card 0, port 8197; every 16th frame -> 24 frames; full Continuity QA (score_images.py, qwen4).
# New keyframe file, output tag, frames folder, scores file and prefix: nothing from 11 Dec is overwritten.
# Log: D:\studio_media\logs\lora\ltx_v3_k403cA.log
# -Two (13 Dec, 2nd pass): ltx_v3_newkf.py --two (one positive line: only two characters, tail stays attached); tag k403cAtwo.
# -Seeds (13 Dec, AD comment 34113ba3 decision 2b): extra seeds; frame extraction is limited to these seeds.
param([switch]$Two, [string]$Seeds = '620201,620202,620203')
$T = if ($Two) { 'two' } else { '' }
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = "D:\studio_media\logs\lora\ltx_v3_k403cA$T.log"
$ff = 'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
$ErrorActionPreference = 'Continue'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
Log 'start'
& .\start_r2.ps1 -Gpus '0' -Port 8197 | Out-File -Append -Encoding utf8 $L
$ok = $false
for ($i = 0; $i -lt 120; $i++) { [Threading.Thread]::Sleep(5000); try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8197/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
Log "server up=$ok"
if ($ok) { & $py -I ltx_v3_newkf.py --full --kf s700403cA $(if ($Two) { '--two' }) --port 8197 --seeds $Seeds 2>&1 | Out-File -Append -Encoding utf8 $L }
Stop-Process -Id (Get-Content 'D:\studio_media\logs\comfy_r2_8197.pid') -ErrorAction SilentlyContinue
[Threading.Thread]::Sleep(8000)
Log 'renders done, server stopped'
$od = "D:\studio_media\tmp\kfqa\vframes_k403cA$T\v3_two_chars"; New-Item -ItemType Directory -Force $od | Out-Null
$want = $Seeds -split ','
Get-ChildItem "D:\studio_media\output\r2_8197\jay9_v3kf\v3_two_chars\*_full_s700403cA${T}_s*.mp4" | Where-Object { $want -contains [regex]::Match($_.Name, '_s(62\d+)_').Groups[1].Value } | ForEach-Object {
  $seed = [regex]::Match($_.Name, '_s(62\d+)_').Groups[1].Value
  & $ff -v error -y -i $_.FullName -vf "select='not(mod(n\,16))'" -fps_mode vfr "$od\__tmp_${seed}_%03d.png"
  $k = 0; Get-ChildItem "$od\__tmp_${seed}_*.png" | Sort-Object Name | ForEach-Object { Move-Item $_.FullName ("$od\ltx25_distilled_full_k403cA${T}_s${seed}_{0:d5}_.png" -f ($k * 16)) -Force; $k++ }
  Log "frames $seed $k"
}
# 2 parallel shards (comfy env, never bare python); rows already in the out file are skipped by score_images.py
$out = "D:\studio_media\logs\lora\v3k403cA${T}_scores.jsonl"
$ps = 0..1 | ForEach-Object { Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList '-I','score_images.py','--root',"D:\studio_media\tmp\kfqa\vframes_k403cA$T",'--glob','v3*','--out',$out,'--prefix',('JAY9V3K403CA' + $T.ToUpper()),'--shard',"$_/2" -RedirectStandardOutput "D:\studio_media\logs\lora\k403cA${T}_score_$_.out" -RedirectStandardError "D:\studio_media\logs\lora\k403cA${T}_score_$_.err" }
$ps | Wait-Process
Log 'QA done'
