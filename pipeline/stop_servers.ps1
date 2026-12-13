# Stops the ComfyUI servers started by start_servers.ps1.
# Safety (JAY-3, 7 Dec 2026): a PID is killed only if that process is the studio Python running ComfyUI on the expected port.
# A stale PID file (process gone, or the PID now belongs to another program after a reboot) is never used to kill anything.
# The PID file itself is removed in every case (owner-approved on JAY-3).
$py = 'D:\studio_media\envs\comfy\python.exe'
foreach ($g in 0,1) {
  $f = "D:\studio_media\logs\comfy_gpu$g.pid"
  if (-not (Test-Path $f)) { continue }
  $id = [int](Get-Content $f)
  $port = 8188 + $g
  $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id" -ErrorAction SilentlyContinue
  if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match "main\.py" -and $p.CommandLine -match "--port\s+$port\b") {
    taskkill /F /T /PID $id 2>$null | Out-Null
    "stopped GPU $g (pid $id)"
  } elseif ($p) {
    "GPU $g : pid $id is not the ComfyUI server ($($p.Name)); left running"
  } else {
    "GPU $g : pid $id was not running"
  }
  Remove-Item $f
}
