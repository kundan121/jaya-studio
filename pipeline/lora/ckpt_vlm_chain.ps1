# JAY-9: after the Mosh render chain (pid given) ends, run vision-model checks 4-6 on every checkpoint test image
# (ckpt_vlm.py; Ollama qwen4 on both cards), then write the tables. A side loop logs both cards' clocks, power and
# throttle reasons every 30 s (card 1 heat watch, owner JAY-9 10 Dec). Log: D:\studio_media\logs\lora\ckpt_chain.log
param([int]$WaitPid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\ckpt_chain.log'
$ErrorActionPreference = 'Continue'
Set-Location 'D:\youtube_channel\pipeline\lora'
if ($WaitPid) { while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
"$(Get-Date -Format s) vlm start" | Out-File -Append -Encoding utf8 $L
$heat = Start-Process -PassThru -WindowStyle Hidden powershell -ArgumentList '-NoProfile', '-Command',
  "while(`$true){ nvidia-smi --query-gpu=timestamp,index,power.draw,clocks.sm,temperature.gpu,fan.speed,clocks_throttle_reasons.active,utilization.gpu --format=csv,noheader | Out-File -Append -Encoding utf8 D:\studio_media\logs\lora\gpu_watch_vlm.csv; Start-Sleep 30 }"
foreach ($lead in 'hollis', 'mosh') {
  & $py -I ckpt_vlm.py --lead $lead 2>&1 | Out-File -Append -Encoding utf8 $L
  & $py -I ckpt_vlm.py --lead $lead --table 2>&1 | Out-File -Encoding utf8 "D:\studio_media\logs\lora\ckpt_vlm_table_$lead.md"
}
Stop-Process -Id $heat.Id -ErrorAction SilentlyContinue
"$(Get-Date -Format s) vlm done" | Out-File -Append -Encoding utf8 $L
