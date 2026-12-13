# JAY-9: after ckpt_chain.ps1 (pid -WaitPid) finishes, Hollis epoch-14 checkpoint (ws2-000012) at LoRA strength 0.6 and 0.8 on all 6
# test shots (same seeds), then score. Log: D:\studio_media\logs\lora\ckpt_chain.log
param([Parameter(Mandatory)][int]$WaitPid)
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\ckpt_chain.log'
while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 }
Set-Location 'D:\youtube_channel\pipeline\lora'
"$(Get-Date -Format s) strength test start" | Out-File -Append -Encoding utf8 $L
foreach ($s in '0.6', '0.8') { & $py -I ckpt_test.py --lead hollis --ckpts ws2-000012 --strength $s 2>&1 | Out-File -Append -Encoding utf8 $L }
$env:CUDA_VISIBLE_DEVICES = ''
& $py -I score_ckpt.py --lead hollis 2>&1 | Select-String '^\|' | Out-File -Encoding utf8 'D:\studio_media\logs\lora\ckpt_table_hollis.md'
& $py -I score_ckpt.py --lead mosh 2>&1 | Select-String '^\|' | Out-File -Encoding utf8 'D:\studio_media\logs\lora\ckpt_table_mosh.md'
"$(Get-Date -Format s) strength test + scoring done" | Out-File -Append -Encoding utf8 $L
