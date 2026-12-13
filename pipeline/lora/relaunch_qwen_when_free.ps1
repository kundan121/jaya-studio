# JAY-9: start one lead's Qwen-Image-2512 LoRA training once a GPU is free again (8 Dec 2026: the JAY-78 music job
# took card 0 while Hollis was starting, and both jobs crawled, so the Hollis training was stopped and waits here).
# Waits for the given process to exit, then for the card to stay under 3 GB used for 2 minutes, then starts
# train_qwen.py detached (same settings and seed; caches are rebuilt). Log: D:\studio_media\lora\<lead>\qwen2512\relaunch.log
param([string]$Lead = 'hollis', [int]$Gpu = 0, [int]$WaitPid = 0)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$d = "D:\studio_media\lora\$Lead\qwen2512"
$log = "$d\relaunch.log"
function Write-Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Write-Log "waiting: pid $WaitPid, then card $Gpu under 3 GB for 2 min"
while ($WaitPid -and (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { Start-Sleep 30 }
Write-Log "pid $WaitPid gone"
$free = 0
while ($free -lt 4) {
  $used = [int]((nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | Where-Object { $_ -match "^$Gpu," }) -split ',')[1].Trim()
  if ($used -lt 3072) { $free++ } else { $free = 0 }
  Start-Sleep 30
}
$env:HF_HUB_OFFLINE = '1'
$p = Start-Process -FilePath $py -ArgumentList '-I', "$here\train_qwen.py", '--lead', $Lead, '--gpu', "$Gpu" `
      -WorkingDirectory $here -WindowStyle Hidden -PassThru `
      -RedirectStandardOutput "$d\launcher_out.log" -RedirectStandardError "$d\launcher_err.log"
"$Lead gpu$Gpu pid $($p.Id) started $(Get-Date -Format s) (relaunch)" | Out-File -Encoding utf8 -Append 'D:\studio_media\lora\qwen_pids.txt'
Write-Log "started train_qwen.py pid $($p.Id)"
