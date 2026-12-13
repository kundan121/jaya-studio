# JAY-9 / JAY-168 (11 Dec 2026, owner: "can't we make it faster?"): test each Mosh v2c checkpoint while training continues,
# so we can pick the earliest one that passes the Art Director's item 4 instead of waiting ~21 h for epoch 16.
# Card 1 only (training holds card 0): ComfyUI on port 8199 under card1_guard.py (owner card 348f6007: stop at memory 100 C).
# Per checkpoint (epoch >= 4): keyframes s700401 + s700403 (same prompt as r4), then on card 1: edge-peak (edge_halo.py) and
# identity (run_qa.py --no-vlm, bbox from the production keyframe report). Vision-model checks (4-6) wait until training ends:
# Ollama would need memory on card 0. Nothing is overwritten. Log: D:\studio_media\logs\lora\v2c_ckpt_watch.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$L = 'D:\studio_media\logs\lora\v2c_ckpt_watch.log'; $d = 'D:\studio_media\lora\mosh\edit2511_v2c'
$done = 'D:\studio_media\logs\lora\v2c_ckpt_done.txt'; if (-not (Test-Path $done)) { New-Item -ItemType File $done | Out-Null }
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$box = @{ '700401' = '793,141,551,783'; '700403' = '673,78,666,850' }   # Mosh boxes in the production-LoRA keyframes (KFQA reports)
$ErrorActionPreference = 'Continue'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
Log 'watch start'
while ($true) {
  $trainer = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'qwen_image_train_network' }
  $ck = Get-ChildItem $d -Filter 'LEmosh_edit2511_v2c-0000*.safetensors' | Sort-Object Name
  $final = Get-Item "$d\LEmosh_edit2511_v2c.safetensors" -ErrorAction SilentlyContinue
  foreach ($c in $ck) {
    $ep = [int]($c.BaseName -replace '.*-0*', '')
    if ($ep -lt 4 -or (Select-String -Path $done -Pattern "^$($c.Name)$" -Quiet)) { continue }
    $s1 = $c.Length; Start-Sleep 30; if ((Get-Item $c.FullName).Length -ne $s1) { continue }   # still being written
    Log "eval $($c.Name) (epoch $ep)"
    if (-not (Get-Process GPU-Z* -ErrorAction SilentlyContinue)) { Start-Process D:\studio_media\tools\gpuz\GPU-Z.2.72.0.exe; Start-Sleep 10 }
    $srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
      -ArgumentList 'main.py','--cuda-device','1','--port','8199','--listen','127.0.0.1',
        '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
        '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
        '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt_c1','--disable-auto-launch' `
      -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8199.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8199.err.log'
    $g = Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList '-I','D:\youtube_channel\pipeline\tools\card1_guard.py',$srv.Id,'D:\studio_media\logs\lora\card1_guard_v2c.jsonl','--limit','100'
    $ok = $false
    for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8199/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
    if ($ok) {
      Set-Location 'D:\youtube_channel\pipeline\lora'
      & $py -I kf_two_chars.py --port 8199 --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora $c.Name --mtag "v2c$ep" 2>&1 | Out-File -Append -Encoding utf8 $L
    } else { Log 'server did not come up' }
    $stopped = -not (Get-Process -Id $srv.Id -ErrorAction SilentlyContinue)
    Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; Start-Sleep 3
    if ($stopped) { Log "card-1 server ended during the job (guard stop?) - see card1_guard_v2c.jsonl" }
    # card-1-only checks
    $env:CUDA_VISIBLE_DEVICES = '1'
    $imgs = Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2c$($ep)_00001_.png"
    $args2 = @(); foreach ($im in $imgs) { $s = [regex]::Match($im.Name, 'kf_s(\d+)_').Groups[1].Value; $args2 += @($im.FullName, $box[$s], "v2c$($ep)_s$s") }
    if ($args2.Count) {
      & $mus -I D:\youtube_channel\pipeline\continuity_qa\edge_halo.py @args2 --out D:\studio_media\logs\lora\v2c_edge_halo.jsonl *>> $L
      foreach ($im in $imgs) { $s = [regex]::Match($im.Name, 'kf_s(\d+)_').Groups[1].Value
        & $py -I D:\youtube_channel\pipeline\continuity_qa\run_qa.py $im.FullName --lead mosh --bbox $box[$s] --no-vlm --device cuda:0 --shot-id "V2CWATCH__ep$($ep)_s$s" *>> $L }
    }
    Remove-Item Env:\CUDA_VISIBLE_DEVICES
    $c.Name | Out-File -Append -Encoding ascii $done
    Log "eval done $($c.Name) images=$($imgs.Count)"
  }
  if (-not $trainer -and $final) { Log 'training finished; watcher exits (full QA: v2c_eval_chain.ps1)'; break }
  if (-not $trainer -and -not $final) { Log 'trainer not running and no final LoRA; watcher exits'; break }
  Start-Sleep 120
}
