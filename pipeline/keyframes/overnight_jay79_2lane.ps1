# JAY-79 overnight queue, part 2 (13 Dec 2026, Art Director; owner via CEO 77d96f1f "why only one GPU").
# Replaces the tail of overnight_jay79.ps1 (props, state wave 1 and variants ran there). Nothing deleted or overwritten.
# Lane A: card 0, dual server 8190 (diffusion card 0, text encoder + VAE card 1), job list forwards.
# Lane B: card 1 only, own server 8189 (--cuda-device 1), job list backwards, under card1_guard (kill at 100 C memory)
#         and card1_pace (-Hot 95 -Cool 88). Starts only if GPU-Z is open and no Ollama model is loaded.
#         Images go to mr8190 like lane A, so QA sees one folder. The power limit is not touched.
# Lanes take jobs through claim files (e05_perf.py --claim-dir). Then a fill pass on card 0 redoes any claimed take
# with no image, then Continuity QA on both cards (lane B server stopped first).
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $here = 'D:\youtube_channel\pipeline\keyframes'; $tools = 'D:\youtube_channel\pipeline\tools'
$log = 'D:\studio_media\logs\jay79_overnight.log'; $logB = 'D:\studio_media\logs\jay79_laneB.log'
$claims = 'D:\studio_media\logs\jay79_perf_claims'
$KF = 'K04a,K04b,K09a,K03b,K06a,K09b,K13a,K13b,K08b,K12b,K02b,K10a,K10b,K01,K01b,K18a,K12a,K02a,K07a,K07b,K16a,K16b,K17a,K17b,K11a,K11b,K15a,K15b'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Set-Location $here
while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? { $_.CommandLine -match 'e05_perf|e05_harmonise' }) { Start-Sleep 20 }
Log 'two-lane performances start'
$A = Start-Process -PassThru -WindowStyle Hidden -FilePath $py -WorkingDirectory $here -ArgumentList '-I','e05_perf.py','--kf',$KF,'--seeds','2','--claim-dir',$claims,'--lane','A' `
  -RedirectStandardOutput 'D:\studio_media\logs\jay79_laneA.out.log' -RedirectStandardError 'D:\studio_media\logs\jay79_laneA.err.log'
# ---- lane B (card 1)
$srv = $null; $B = $null; $why = ''
for ($i = 0; $i -lt 240; $i++) {   # wait up to 2 h for GPU-Z (needs the owner's UAC click)
  if (Get-Process GPU-Z* -ErrorAction SilentlyContinue) { break }; Start-Sleep 30 }
$ps = try { (Invoke-RestMethod http://127.0.0.1:11434/api/ps -TimeoutSec 10).models.Count } catch { 0 }
if (-not (Get-Process GPU-Z* -ErrorAction SilentlyContinue)) { $why = 'GPU-Z not open after 2 h' }
elseif ($ps -gt 0) { $why = "an Ollama model is loaded ($ps)" }
if ($why) { Log "lane B not started: $why; card 0 does all jobs" }
else {
  $lockfs = $null
  try { $lockfs = [IO.File]::Open('D:\studio_media\tmp\card1.lock', 'OpenOrCreate', 'ReadWrite', 'None') } catch { $why = 'card1.lock held by another card-1 job' }
  if ($why) { Log "lane B not started: $why" } else {
    $srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
      -ArgumentList 'main.py','--cuda-device','1','--port','8189','--listen','127.0.0.1',
        '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
        '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
        '--output-directory','D:\studio_media\output\mr8190','--temp-directory','D:\studio_media\tmp\comfy8189','--disable-auto-launch' `
      -RedirectStandardOutput 'D:\studio_media\logs\comfy_8189_jay79.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_8189_jay79.err.log'
    Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList '-I',"$tools\card1_guard.py",$srv.Id,'D:\studio_media\logs\card1_guard_jay79.jsonl','--limit','100'
    Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList '-I',"$tools\card1_pace.py",$srv.Id,'D:\studio_media\logs\card1_pace_jay79.jsonl','--hot','95','--cool','88'
    $ok = $false
    for ($i = 0; $i -lt 60; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8189/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
    $pl = (& nvidia-smi -i 1 --query-gpu=power.limit --format=csv,noheader) -join ''
    Log "lane B server up=$ok pid=$($srv.Id) card1_power_limit=$pl pace=95/88 guard=100"
    if ($ok) {
      $B = Start-Process -PassThru -WindowStyle Hidden -FilePath $py -WorkingDirectory $here -ArgumentList '-I','e05_perf.py','--kf',$KF,'--seeds','2','--claim-dir',$claims,'--lane','B',
        '--reverse','--single-gpu','--port','8189','--outdir','D:\studio_media\output\mr8190' -RedirectStandardOutput $logB -RedirectStandardError 'D:\studio_media\logs\jay79_laneB.err.log'
    }
  }
}
# ---- wait; if the card-1 server dies (guard stop), stop lane B so it claims nothing more
while (-not $A.HasExited -or ($B -and -not $B.HasExited)) {
  if ($B -and -not $B.HasExited -and $srv.HasExited) { Log 'lane B server exited (guard?); stopping lane B'; Stop-Process -Id $B.Id -Force }
  Start-Sleep 30
}
if ($srv -and -not $srv.HasExited) { Stop-Process -Id $srv.Id; Start-Sleep 5 }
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
