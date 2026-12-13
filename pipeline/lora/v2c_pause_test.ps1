# JAY-168, owner card 91366829 (11 Dec 2026, option B): pause the Mosh v2c retrain at epochs 8, 10, 12, 14, test on card 0,
# resume from the saved state unless the checkpoint passes the automatic part of the Art Director's item 4.
#   automatic part (both seeds 700401, 700403, same prompt as r4): Mosh full-QA verdict PASS; Mosh CLIP (check 3) >= the
#   production LoRA on the same seed (0.8743 / 0.9173, KFQA); edge-peak rim mean <= 0.60 (clean s700306 = 0.42).
#   If it passes, training stays PAUSED (status HOLD) for the by-eye 4x rim check; the engineer resumes or posts it.
# musubi --resume restores weights/optimizer/RNG but restarts its epoch counter at 0, so each resumed segment runs only the
# remaining epochs under its own name: LEmosh_edit2511_v2c_from<S>-0000NN = true epoch S+NN. All states are kept.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File v2c_pause_test.ps1 [-Start 0] [-Epochs 8,10,12,14]
param([int]$Start = 0, [int[]]$Epochs = @(8, 10, 12, 14))
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$d = 'D:\studio_media\lora\mosh\edit2511_v2c'; $L = 'D:\studio_media\logs\lora\v2c_pause_test.log'
$S = 'D:\studio_media\logs\lora\v2c_pause_test_status.jsonl'; $here = 'D:\youtube_channel\pipeline\lora'
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$base = @{ '700401' = 0.8743; '700403' = 0.9173 }
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
function Status($o) { ($o | ConvertTo-Json -Compress -Depth 5) | Out-File -Append -Encoding utf8 $S }
function CkName($seg, $ep) { if ($seg -eq 0) { "LEmosh_edit2511_v2c-{0:D6}" -f $ep } else { "LEmosh_edit2511_v2c_from$seg-{0:D6}" -f ($ep - $seg) } }
function Trainers { Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train_qwen_edit\.py' -and $_.CommandLine -match 'edit2511_v2c' } }

function Wait-State($name) {
  $sd = "$d\$name-state"
  while ($true) {
    if ((Test-Path "$d\$name.safetensors") -and (Test-Path "$sd\random_states_0.pkl") -and (Test-Path "$sd\optimizer.bin")) {
      $s1 = (Get-ChildItem $sd | Measure-Object Length -Sum).Sum; Start-Sleep 60
      $s2 = (Get-ChildItem $sd | Measure-Object Length -Sum).Sum
      if ($s1 -eq $s2 -and $s2 -gt 800MB) { return $sd }
    }
    if (-not (Trainers)) { return $null }
    Start-Sleep 30
  }
}

function Eval-Ckpt($ep, $file) {
  $srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
    -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
      '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
      '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
      '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
    -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
  $ok = $false
  for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
  Log "epoch $ep server up=$ok"
  Set-Location $here
  if ($ok) { & $py -I kf_two_chars.py --port 8196 --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora $file --mtag "v2c$ep" 2>&1 | Out-File -Append -Encoding utf8 $L }
  Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; Start-Sleep 5
  $q = "D:\studio_media\tmp\kfqa\v3_v2c_e$ep"; New-Item -ItemType Directory -Force $q | Out-Null
  $imgs = Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2c$($ep)_00001_.png"
  foreach ($im in $imgs) { Copy-Item $im.FullName $q }
  Set-Location 'D:\youtube_channel\pipeline\model_refresh'
  & $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob "v3_v2c_e$ep" --out 'D:\studio_media\logs\lora\kf_scores_v2c.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
  Set-Location $here
  $env:CUDA_VISIBLE_DEVICES = '0'
  $pv = 'D:\studio_media\tmp\kfqa\v2c_preview'
  & $mus -I ckpt_preview_rim.py --scores 'D:\studio_media\logs\lora\kf_scores_v2c.jsonl' --out "$pv\rim.jsonl" --zoom-dir "$pv\zoom" @($imgs | ForEach-Object { $_.FullName }) 2>&1 | Out-File -Append -Encoding utf8 $L
  & $py -I ckpt_preview_clip.py "$pv\rim.jsonl" "$pv\clip.jsonl" 2>&1 | Out-File -Append -Encoding utf8 $L
  Remove-Item Env:\CUDA_VISIBLE_DEVICES
  Set-Location $here
  # decide (automatic part only)
  $res = @{}
  foreach ($seed in '700401', '700403') {
    $qa = Get-Content 'D:\studio_media\logs\lora\kf_scores_v2c.jsonl' -ErrorAction SilentlyContinue | ForEach-Object { $_ | ConvertFrom-Json } |
      Where-Object { $_.lead -eq 'mosh' -and $_.model -eq "kf_s$($seed)_h1_x_n_v2c$($ep)_00001_" } | Select-Object -Last 1
    $rim = Get-Content "$pv\rim.jsonl" | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $_.image -like "*kf_s$($seed)_h1_x_n_v2c$($ep)_00001_.png" } | Select-Object -Last 1
    $res[$seed] = @{ verdict = $qa.verdict; clip = $qa.c3_clip; clip_base = $base[$seed]; rim = $rim.rim_peak.mean; rim_share = $rim.rim_peak.share_over_5
      checks = "$($qa.check1)/$($qa.check3)/$($qa.check4)/$($qa.check5)/$($qa.check6)"; c5 = $qa.check5_fails; c6 = $qa.check6_fails }
  }
  $pass = $true
  foreach ($seed in '700401', '700403') { $r = $res[$seed]
    if ($r.verdict -ne 'PASS' -or $null -eq $r.clip -or [double]$r.clip -lt $base[$seed] -or $null -eq $r.rim -or [double]$r.rim -gt 0.60) { $pass = $false } }
  return @{ pass = $pass; seeds = $res; images = $imgs.Count }
}

function Resume($ep, $statedir) {
  $out = "$d\launcher_v2c_from$ep"
  $p = Start-Process -PassThru -WindowStyle Hidden -FilePath $mus -WorkingDirectory $here -ArgumentList '-I', "$here\train_qwen_edit.py",
    '--lead','mosh','--gpu','0','--dataset','dataset_v2c_qa','--outdir','edit2511_v2c','--cachedir','cache_edit2511_v2c',
    '--tag',"v2c_from$ep",'--task','JAY-168','--epochs',"$(16 - $ep)",'--resume',$statedir,'--skip_cache','--skip_sha','--keep_all_states',
    '--note',"resumed_segment_from_true_epoch_${ep}_card_91366829_option_B" `
    -RedirectStandardOutput "$out.out.log" -RedirectStandardError "$out.err.log"
  Log "resumed from $statedir as v2c_from$ep (pid $($p.Id))"
  $tl = "$d\train_v2c_from$ep.log"; $t0 = Get-Date
  while (((Get-Date) - $t0).TotalMinutes -lt 25) {
    Start-Sleep 30
    $last = Get-Content $tl -Tail 1 -ErrorAction SilentlyContinue
    if ($last -match 'steps:.*\s[1-9]\d*/\d+ \[') { Log "resume OK: $($last.Substring([math]::Max(0, $last.Length - 90)))"; return $true }
    if (-not (Get-Process -Id $p.Id -ErrorAction SilentlyContinue)) { break }
  }
  Log "RESUME FAILED for v2c_from$ep (see $tl)"; Status @{ epoch = $ep; status = 'RESUME_FAILED'; log = $tl }; return $false
}

Log "pause-test start (segment start $Start, epochs $($Epochs -join ','))"
$seg = $Start
foreach ($ep in $Epochs) {
  $name = CkName $seg $ep
  Log "waiting for $name (true epoch $ep)"
  $sd = Wait-State $name
  if (-not $sd) { Log "trainer gone before epoch $ep state; stopping"; Status @{ epoch = $ep; status = 'TRAINER_GONE' }; exit 1 }
  foreach ($t in Trainers) { & taskkill /PID $t.ProcessId /T /F 2>&1 | Out-File -Append -Encoding utf8 $L }
  Start-Sleep 20
  Log "paused at epoch $ep ($sd)"
  $r = Eval-Ckpt $ep "$name.safetensors"
  Status @{ epoch = $ep; file = "$d\$name.safetensors"; state = $sd; auto_pass = $r.pass; images = $r.images; seeds = $r.seeds; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
  if ($r.pass) { Log "epoch $ep passes the automatic checks: HOLD (training paused) for the by-eye 4x check"; Status @{ epoch = $ep; status = 'HOLD' }; exit 0 }
  if (-not (Resume $ep $sd)) { exit 1 }
  $seg = $ep
}
# last segment runs to epoch 16; test the final file the same way (no pause needed)
$final = if ($seg -eq 0) { 'LEmosh_edit2511_v2c' } else { "LEmosh_edit2511_v2c_from$seg" }
Log "waiting for the final $final (true epoch 16)"
while (-not (Test-Path "$d\$final.safetensors") -or (Trainers)) { if (-not (Trainers) -and -not (Test-Path "$d\$final.safetensors")) { Log 'trainer gone, no final'; Status @{ epoch = 16; status = 'TRAINER_GONE' }; exit 1 }; Start-Sleep 60 }
$r = Eval-Ckpt 16 "$final.safetensors"
Status @{ epoch = 16; file = "$d\$final.safetensors"; auto_pass = $r.pass; images = $r.images; seeds = $r.seeds; status = 'FINAL'; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
Log 'pause-test done (final tested)'
