# JAY-83 chain 5: Continuity QA scoring after all round-2 renders (chain 4) finish. The vision model needs both cards,
# so our test server 8193 is stopped first (ours: started by start_r2.ps1 for JAY-83). Scorers skip images already scored.
param([int]$WaitPid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
if ($WaitPid) { while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
"$(Get-Date -Format s) chain5 (QA) start" | Out-File -Append "$L\r2_chain.log"
$id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8193.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8193\b') { taskkill /F /T /PID $id | Out-Null }
Start-Sleep 15
$R = 'D:\studio_media\output\r2_8193\jay83'
# 1) video clips: every 16th frame, then QA per frame
& $py -I -X utf8 "$mr\extract_frames.py" --src $R --out 'D:\studio_media\output\jay83_vframes' *>> "$L\r2_vscore.log"
& $py -I -X utf8 "$mr\score_images.py" --root 'D:\studio_media\output\jay83_vframes' --glob 'v*' --out "$L\video_scores_r2.jsonl" --prefix jay83 *>> "$L\r2_vscore.log"
# 2) Qwen-Image-2.1 EVAL stills (and any other unscored stills on 8193)
& $py -I -X utf8 "$mr\score_images.py" --root $R --glob 't*' --out "$L\image_scores_r2.jsonl" --prefix jay83 *>> "$L\r2_iscore.log"
"$(Get-Date -Format s) chain5 (QA) done" | Out-File -Append "$L\r2_chain.log"
