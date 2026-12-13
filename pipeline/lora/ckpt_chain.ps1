# JAY-9: render the LoRA checkpoint test set on the checkpoint-test server (port 8196, card 0): Hollis (all checkpoints),
# then Mosh (checkpoints saved so far), then score checks 1 and 3 on the CPU (score_ckpt.py). Log: D:\studio_media\logs\lora\ckpt_chain.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\ckpt_chain.log'
Set-Location 'D:\youtube_channel\pipeline\lora'
"$(Get-Date -Format s) start" | Out-File -Append -Encoding utf8 $L
& $py -I ckpt_test.py --lead hollis 2>&1 | Out-File -Append -Encoding utf8 $L
& $py -I ckpt_test.py --lead mosh --ckpts 'none,ws2-000002,ws2-000004,ws2-000006,ws2-000008' 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) renders done" | Out-File -Append -Encoding utf8 $L
