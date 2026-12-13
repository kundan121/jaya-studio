# Starts one ComfyUI server per RTX 3090 (GPU0 -> 8188, GPU1 -> 8189), shared model folder.
# Usage: right-click > Run with PowerShell, or double-click start_servers.bat.
param([int[]]$Gpus = @(0,1), [switch]$NoSage)
$media = 'D:\studio_media'
$py    = "$media\envs\comfy\python.exe"
$comfy = "$media\comfyui"
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PATH = "$media\tools\ffmpeg\bin;$env:PATH"
$env:TEMP = "$media\tmp"; $env:TMP = $env:TEMP
$env:TRITON_DEFAULT_FP_FUSION = '1'
New-Item -ItemType Directory -Force "$media\logs","$media\output","$media\tmp" | Out-Null
foreach ($g in $Gpus) {
  $port = 8188 + $g
  $args = @('main.py','--cuda-device',$g,'--port',$port,'--listen','127.0.0.1',
            '--extra-model-paths-config',"$here\extra_model_paths.yaml",
            '--output-directory',"$media\output\gpu$g",'--temp-directory',"$media\tmp\gpu$g",
            '--disable-auto-launch')
  if (-not $NoSage) { $args += '--use-sage-attention' }
  $p = Start-Process -FilePath $py -ArgumentList $args -WorkingDirectory $comfy -PassThru -WindowStyle Minimized `
        -RedirectStandardOutput "$media\logs\comfy_gpu$g.out.log" -RedirectStandardError "$media\logs\comfy_gpu$g.err.log"
  $p.Id | Out-File "$media\logs\comfy_gpu$g.pid" -Encoding ascii
  "GPU $g -> http://127.0.0.1:$port (pid $($p.Id))"
}
& "$here\start_idle_guard.ps1"  # JAY-66: frees VRAM of a server left idle with models loaded
