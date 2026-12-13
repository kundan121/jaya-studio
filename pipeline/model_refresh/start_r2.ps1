# JAY-83: start ONE round-2 test server. -Gpus '1' (one card) or '0,1' (CFG split). Default port 8191.
# Uses extra_model_paths_r2.yaml (adds C:\work\studio_media_r2\models). Does not touch 8188/8189/8190.
# Stop: Stop-Process -Id (Get-Content D:\studio_media\logs\comfy_r2_<port>.pid)
param([string]$Gpus = '1', [int]$Port = 8191, [switch]$NoSage)
$media = 'D:\studio_media'
$py    = "$media\envs\comfy\python.exe"
$comfy = "$media\comfyui"
$here  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$env:PATH = "$media\tools\ffmpeg\bin;$env:PATH"
$env:TEMP = "$media\tmp"; $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force "$media\logs","$media\output\r2_$Port","$media\tmp\r2_$Port" | Out-Null
$a = @('main.py','--cuda-device',$Gpus,'--port',$Port,'--listen','127.0.0.1',
       '--extra-model-paths-config',"$here\extra_model_paths_r2.yaml",
       '--output-directory',"$media\output\r2_$Port",'--temp-directory',"$media\tmp\r2_$Port",
       '--disable-auto-launch')
if (-not $NoSage) { $a += '--use-sage-attention' }
$p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $comfy -PassThru -WindowStyle Minimized `
      -RedirectStandardOutput "$media\logs\comfy_r2_$Port.out.log" -RedirectStandardError "$media\logs\comfy_r2_$Port.err.log"
$p.Id | Out-File "$media\logs\comfy_r2_$Port.pid" -Encoding ascii
"round-2 test server (GPUs $Gpus) -> http://127.0.0.1:$Port (pid $($p.Id))"