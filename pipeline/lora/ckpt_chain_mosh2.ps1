# JAY-9 (10 Dec 2026, after Mosh training ended): start the checkpoint-test server on card 0 (port 8196), render Mosh epochs 12/14/16
# (ws2-000010, ws2-000012, final) x 6 shots, then the "legs" prompt test on the sitting shot (jeans bug), score checks 1+3 on the CPU,
# then stop the server so both cards are free for the vision-model QA. Card 1 stays idle (heat, owner JAY-9).
# Log: D:\studio_media\logs\lora\ckpt_chain.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\ckpt_chain.log'
$ErrorActionPreference = 'Continue'
Set-Location 'D:\youtube_channel\pipeline\lora'
"$(Get-Date -Format s) mosh2 start" | Out-File -Append -Encoding utf8 $L
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
$srv.Id | Out-File -Encoding ascii 'D:\studio_media\logs\comfy_ckpt_8196.pid'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
"$(Get-Date -Format s) server pid $($srv.Id) up=$ok" | Out-File -Append -Encoding utf8 $L
if ($ok) {
  & $py -I ckpt_test.py --lead mosh --ckpts 'ws2-000010,ws2-000012,final' 2>&1 | Out-File -Append -Encoding utf8 $L
  & $py -I ckpt_test.py --lead mosh --ckpts 'none,ws2-000004,ws2-000012,final' --shots 3-3 --variant legs `
      --suffix 'He wears no trousers and no shoes: bare warm-grey fur legs and bare dark-brown paw feet.' 2>&1 | Out-File -Append -Encoding utf8 $L
  "$(Get-Date -Format s) mosh2 renders done" | Out-File -Append -Encoding utf8 $L
}
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue
& $py -I score_ckpt.py --lead mosh 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) mosh2 scoring done" | Out-File -Append -Encoding utf8 $L
