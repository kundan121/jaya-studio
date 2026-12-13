# JAY-9: start both Qwen-Image-2512 LoRA trainings as detached processes, one lead per RTX 3090.
# Frees ComfyUI (port 8190) and the Ollama vision model first (pipeline\gpu_release.py, JAY-66).
# Each train_qwen.py caches latents and text-encoder outputs, waits for the verified bf16 base model, then trains.
# Logs: D:\studio_media\lora\<lead>\qwen2512\train.log and launcher_*.log; PIDs in D:\studio_media\lora\qwen_pids.txt
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$comfy = 'D:\studio_media\envs\comfy\python.exe'
$py = 'D:\studio_media\envs\musubi\Scripts\python.exe'
& $comfy -I -c "import sys; sys.path.insert(0, r'$((Split-Path -Parent $here))'); import gpu_release as g; g.free_comfy(8190, why='JAY-9 LoRA training'); g.ollama_unload(None, why='JAY-9 LoRA training')"
$env:HF_HUB_OFFLINE = '1'
$pids = @()
foreach ($job in @(@{lead='hollis'; gpu='0'}, @{lead='mosh'; gpu='1'})) {
  $d = "D:\studio_media\lora\$($job.lead)\qwen2512"
  New-Item -ItemType Directory -Force $d | Out-Null
  $p = Start-Process -FilePath $py -ArgumentList '-I', "$here\train_qwen.py", '--lead', $job.lead, '--gpu', $job.gpu `
        -WorkingDirectory $here -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput "$d\launcher_out.log" -RedirectStandardError "$d\launcher_err.log"
  $pids += "$($job.lead) gpu$($job.gpu) pid $($p.Id) started $(Get-Date -Format s)"
}
$pids | Out-File -Encoding utf8 -Append 'D:\studio_media\lora\qwen_pids.txt'
$pids
