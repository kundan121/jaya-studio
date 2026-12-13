# JAY-62: starts ONE ComfyUI server that sees BOTH RTX 3090s (port 8190), for the multi-GPU tests
# (Select Model/CLIP/VAE Device and MultiGPU CFG Split are built into ComfyUI 0.46).
# Does not touch the per-GPU servers on 8188/8189. Stop it with: Stop-Process -Id (Get-Content D:\studio_media\logs\comfy_dual.pid)
param([switch]$NoSage, [int]$Port = 8190)
$media = 'D:\studio_media'
$py    = "$media\envs\comfy\python.exe"
$comfy = "$media\comfyui"
$here  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$env:PATH = "$media\tools\ffmpeg\bin;$env:PATH"
$env:TEMP = "$media\tmp"; $env:TMP = $env:TEMP
$env:TRITON_DEFAULT_FP_FUSION = '1'
New-Item -ItemType Directory -Force "$media\logs","$media\output\mr$Port","$media\tmp\mr$Port" | Out-Null
$a = @('main.py','--cuda-device','0,1','--port',$Port,'--listen','127.0.0.1',
       '--extra-model-paths-config',"$here\extra_model_paths.yaml",
       '--output-directory',"$media\output\mr$Port",'--temp-directory',"$media\tmp\mr$Port",
       '--disable-auto-launch')
if (-not $NoSage) { $a += '--use-sage-attention' }
$p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $comfy -PassThru -WindowStyle Minimized `
      -RedirectStandardOutput "$media\logs\comfy_dual.out.log" -RedirectStandardError "$media\logs\comfy_dual.err.log"
$p.Id | Out-File "$media\logs\comfy_dual.pid" -Encoding ascii
"dual-GPU server -> http://127.0.0.1:$Port (pid $($p.Id))"
& "$here\start_idle_guard.ps1"  # JAY-66: frees VRAM of a server left idle with models loaded
