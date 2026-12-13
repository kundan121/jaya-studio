# JAY-83 chain 2: after chain 1 (sage server on 8193 is up): Wan Q8 two-character shot (missed when the first batch harness was stopped),
# and the CFG-split speed route with fp8_scaled experts + sage.
param([int]$WaitPid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
if ($WaitPid) { while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
"$(Get-Date -Format s) chain2 start" | Out-File -Append "$L\r2_chain.log"
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_fp8_cfgsplit_sage_720p *>> "$L\r2_vid_8193_fp8split.log"
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --tests v3_two_chars --only wan22_q8_720p *>> "$L\r2_vid_8193_q8_v3.log"
"$(Get-Date -Format s) chain2 done" | Out-File -Append "$L\r2_chain.log"
