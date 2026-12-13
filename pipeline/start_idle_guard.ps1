# JAY-66: starts the GPU idle guard (gpu_release.py --watch) if it is not already running.
# It frees a ComfyUI server (8188/8189/8190) whose queue has been empty, with no new job, for -IdleMin minutes
# (once per idle period). A plain background process, not a Windows service or scheduled task. stop_servers.ps1 stops it.
param([double]$IdleMin = 3)
$media = 'D:\studio_media'
$py    = "$media\envs\comfy\python.exe"
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidf  = "$media\logs\gpu_idle_guard.pid"
if (Test-Path $pidf) {
  $id = [int](Get-Content $pidf)
  $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id" -ErrorAction SilentlyContinue
  if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match 'gpu_release\.py' -and $p.CommandLine -match '--watch') {
    "idle guard already running (pid $id)"; return
  }
}
New-Item -ItemType Directory -Force "$media\logs" | Out-Null
$p = Start-Process -FilePath $py -ArgumentList @('-I', "$here\gpu_release.py", '--watch', '--idle-min', $IdleMin) `
      -PassThru -WindowStyle Hidden `
      -RedirectStandardOutput "$media\logs\gpu_idle_guard.out.log" -RedirectStandardError "$media\logs\gpu_idle_guard.err.log"
$p.Id | Out-File $pidf -Encoding ascii
"idle guard started (pid $($p.Id), frees an idle ComfyUI server after $IdleMin min)"
