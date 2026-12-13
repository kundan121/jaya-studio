# JAY-79 overnight queue, part 3 (13 Dec 2026 23:30, Art Director). Takes over from overnight_jay79_2lane.ps1.
# Found: lane A (8190) kept its text encoder + VAE on card 1, which the card-1 lane fills (23.9 GB), so a card-0 take
# took 51 min instead of ~6. Lane A now runs --single-gpu (text encoder + VAE on card 0 = gpu:0 of 8190).
# Lane B (card 1, server 8189 under guard + pace) is already running and is adopted as it is (pids given as args).
# Nothing deleted or overwritten.
param([int]$OrphanTake, [int]$LaneB, [int]$Srv)
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $here = 'D:\youtube_channel\pipeline\keyframes'
$log = 'D:\studio_media\logs\jay79_overnight.log'; $claims = 'D:\studio_media\logs\jay79_perf_claims'
$KF = 'K04a,K04b,K09a,K03b,K06a,K09b,K13a,K13b,K08b,K12b,K02b,K10a,K10b,K01,K01b,K18a,K12a,K02a,K07a,K07b,K16a,K16b,K17a,K17b,K11a,K11b,K15a,K15b'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
function Alive($id) { [bool](Get-Process -Id $id -ErrorAction SilentlyContinue) }
Set-Location $here
$lockfs = $null; try { $lockfs = [IO.File]::Open('D:\studio_media\tmp\card1.lock', 'OpenOrCreate', 'ReadWrite', 'None') } catch {}
Log "driver v2: lane A to --single-gpu; adopting lane B pid=$LaneB server=$Srv; waiting for take pid=$OrphanTake"
while (Alive $OrphanTake) { Start-Sleep 10 }
$A = Start-Process -PassThru -WindowStyle Hidden -FilePath $py -WorkingDirectory $here -ArgumentList '-I','e05_perf.py','--kf',$KF,'--seeds','2','--claim-dir',$claims,'--lane','A1','--single-gpu' `
  -RedirectStandardOutput 'D:\studio_media\logs\jay79_laneA1.out.log' -RedirectStandardError 'D:\studio_media\logs\jay79_laneA1.err.log'
Log "lane A1 (card 0 only) pid=$($A.Id)"
while (-not $A.HasExited -or (Alive $LaneB)) {
  if ((Alive $LaneB) -and -not (Alive $Srv)) { Log 'lane B server exited (guard?); stopping lane B'; Stop-Process -Id $LaneB -Force }
  Start-Sleep 30
}
if (Alive $Srv) { Stop-Process -Id $Srv; Start-Sleep 5 }
if ($lockfs) { $lockfs.Close() }
Log 'lanes done; fill pass on card 0'
& $py -I e05_perf.py --kf $KF --seeds 2 --skip-existing --lane fill 2>&1 | Out-File -Append -Encoding utf8 $log
Log 'performances done'
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --comfy 8190 2>&1 | Out-File -Append -Encoding utf8 $log
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
$w = @(); foreach ($k in 0, 1) { $w += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList '-I','score_images.py','--root','D:\studio_media\output\mr8190\jay79_perf','--glob','t*','--out','D:\studio_media\logs\continuity_qa\jay79_perf_scores.jsonl','--prefix','jay79perf','--cast','--shard',"$k/2" -RedirectStandardOutput "D:\studio_media\logs\jay79_perfqa_w$k.out.log" -RedirectStandardError "D:\studio_media\logs\jay79_perfqa_w$k.err.log" }
$w | Wait-Process
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --ollama 2>&1 | Out-File -Append -Encoding utf8 $log
Log 'perf QA done'
