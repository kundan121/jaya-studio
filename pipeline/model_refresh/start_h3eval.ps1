# JAY-107: start the MiniMax H3 EVALUATION-ONLY test server on ONE card (default port 8194, no sage, Triton backend
# for the HyperFlow INT8 convrot kernels). Loads only extra_model_paths_h3eval.yaml; outputs go to C:\work\...\eval_h3\output.
# Stop: Stop-Process -Id (Get-Content D:\studio_media\logs\comfy_h3eval_<port>.pid)
param([Parameter(Mandatory)][string]$Gpu, [int]$Port = 8194)
$media = 'D:\studio_media'
$py    = "$media\envs\comfy\python.exe"
$comfy = "$media\comfyui"
$here  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$out   = 'C:\work\studio_media_r2\eval_h3\output'
$tmp   = 'C:\work\studio_media_r2\eval_h3\tmp'
$env:PATH = "$media\tools\ffmpeg\bin;$env:PATH"
$env:TEMP = $tmp; $env:TMP = $tmp
New-Item -ItemType Directory -Force "$media\logs",$out,$tmp | Out-Null
$a = @('main.py','--cuda-device',$Gpu,'--port',$Port,'--listen','127.0.0.1',
       '--extra-model-paths-config',"$here\extra_model_paths_h3eval.yaml",
       '--output-directory',$out,'--temp-directory',$tmp,'--enable-triton-backend','--disable-auto-launch')
$p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $comfy -PassThru -WindowStyle Minimized `
      -RedirectStandardOutput "$media\logs\comfy_h3eval_$Port.out.log" -RedirectStandardError "$media\logs\comfy_h3eval_$Port.err.log"
$p.Id | Out-File "$media\logs\comfy_h3eval_$Port.pid" -Encoding ascii
"H3 eval server (GPU $Gpu) -> http://127.0.0.1:$Port (pid $($p.Id))"
