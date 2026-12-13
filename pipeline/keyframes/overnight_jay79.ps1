# JAY-79 overnight queue (13 Dec 2026, Art Director). Detached; sequential; nothing deleted or overwritten.
# 1 prop sheets (Qwen-Image-2512, 2 seeds)  2 state plates wave 1 (Edit-2511 bf16, 2 seeds)
# 3 Mosh variant-sheet candidates (flattened, soaked; for the owner card)  4 keyframe performances (2 seeds)
# 5 Continuity QA on the performances (plain backgrounds) + no-extra-characters check
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $here = 'D:\youtube_channel\pipeline\keyframes'; $log = 'D:\studio_media\logs\jay79_overnight.log'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Set-Location $here
while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? { $_.CommandLine -match 'e05_harmonise|e05_perf|take\.py' }) { Start-Sleep 30 }
Log 'start'
& $py -I e05_props.py --seeds 2 2>&1 | Out-File -Append -Encoding utf8 $log; Log 'props done'
& $py -I e05_state_plates.py --states HALL-1b,HALL-1d,HALL-2b,HALL-3b,HALL-3d,BATH-1b,KIT-1b,KIT-2b --seeds 2 2>&1 | Out-File -Append -Encoding utf8 $log; Log 'states wave 1 done'
& $py -I e05_perf.py --kf VFLAT-top,VFLAT-side,VFLAT-front,VSOAK-front,VSOAK-34,VSOAK-side --seeds 2 2>&1 | Out-File -Append -Encoding utf8 $log; Log 'variants done'
& $py -I e05_perf.py --kf K04a,K04b,K09a,K03b,K06a,K09b,K13a,K13b,K08b,K12b,K02b,K10a,K10b,K01,K01b,K18a,K12a,K02a,K07a,K07b,K16a,K16b,K17a,K17b,K11a,K11b,K15a,K15b --seeds 2 2>&1 | Out-File -Append -Encoding utf8 $log; Log 'performances done'
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --comfy 8190 2>&1 | Out-File -Append -Encoding utf8 $log
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
$w = @(); foreach ($k in 0, 1) { $w += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList '-I','score_images.py','--root','D:\studio_media\output\mr8190\jay79_perf','--glob','t*','--out','D:\studio_media\logs\continuity_qa\jay79_perf_scores.jsonl','--prefix','jay79perf','--cast','--shard',"$k/2" -RedirectStandardOutput "D:\studio_media\logs\jay79_perfqa_w$k.out.log" -RedirectStandardError "D:\studio_media\logs\jay79_perfqa_w$k.err.log" }
$w | Wait-Process
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --ollama 2>&1 | Out-File -Append -Encoding utf8 $log
Log 'perf QA done'
