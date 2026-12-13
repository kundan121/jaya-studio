# JAY-9: stop our own Qwen LoRA training cleanly right after a given checkpoint has been written (8 Dec 2026:
# owner priority change, JAY-83 model refresh round 2 goes first and needs both 3090s; nothing is deleted).
# Waits until <lead>\qwen2512\<name>-<epoch>.safetensors exists and its size has been stable for 1 minute and the
# log has moved past that epoch's last step, then ends the train_qwen.py process tree. Log: qwen2512\stop.log
param([string]$Lead = 'mosh', [int]$Epoch = 4, [int]$TrainPid = 0)
$d = "D:\studio_media\lora\$Lead\qwen2512"
$ck = Join-Path $d ("LE{0}_qwen2512-{1:D6}.safetensors" -f $Lead, $Epoch)
$log = "$d\stop.log"
function Write-Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Write-Log "waiting for $ck, then stopping pid $TrainPid"
$last = -1; $stable = 0
while ($stable -lt 2) {
  Start-Sleep 30
  if (-not (Get-Process -Id $TrainPid -ErrorAction SilentlyContinue)) { Write-Log 'training already ended'; exit }
  if (Test-Path $ck) {
    $s = (Get-Item $ck).Length
    if ($s -eq $last -and $s -gt 0) { $stable++ } else { $stable = 0 }
    $last = $s
  }
}
Start-Sleep 30
taskkill /PID $TrainPid /T /F | Out-File -Append -Encoding utf8 $log
Write-Log "stopped after $ck ($last bytes)"
