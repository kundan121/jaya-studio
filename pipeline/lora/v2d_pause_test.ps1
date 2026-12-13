# JAY-168, Art Director comment ac37b538 (12 Dec 2026, option 2a): Mosh v2d warm start (from v2c epoch 16, 4 epochs).
# Pause at epoch 2, test on card 0 (as option B), resume; test the final epoch 4 the same way.
#   0. at the epoch-2 pause first: Hollis hands question H-M4b on the positive (v2c e8 s700401) and negative
#      (current LoRA s700401) frames -> logs\lora\hands_m4b_test.jsonl
#   1. keyframes s700401 + s700403, same prompt, with the checkpoint; full Continuity QA (now including H-M4b);
#      Mosh CLIP; edge-peak rim; 4x crops.
#   automatic part (both seeds): Mosh QA PASS; Mosh CLIP >= production LoRA - 0.01 (AD clarification: 0.8743 / 0.9173);
#   rim is a before/after number, not a pass line. The gate is the Art Director's eye at 4x.
#   HOLD (training stays paused) only when the automatic part passes AND rim <= 0.60 on both seeds; otherwise resume.
# musubi --resume restarts its epoch counter: LEmosh_edit2511_v2d_from2-000002 would be true epoch 4; the final file of a
# resumed segment is LEmosh_edit2511_v2d_from2.safetensors (= true epoch 4). All states are kept.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File v2d_pause_test.ps1
# -Card1 (owner comment f17bd95c, card 1 capped at 150 W): NO pause. At each epoch in -Epochs the keyframes are made on
#   card 1 (card1_kf_render.ps1) while card 0 keeps training (a pause would lose every step after the save on resume).
#   The vision-model QA (needs both cards) for those epochs, and the hands test, run after training ends, together with
#   the final epoch, which is rendered on card 0 as before. If card 1 fails (guard stop / no images), the epoch is
#   rendered on card 0 at the end instead.
param([int]$Start = 0, [int[]]$Epochs = @(2), [int]$Total = 4, [switch]$Card1)
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$d = 'D:\studio_media\lora\mosh\edit2511_v2d'; $L = 'D:\studio_media\logs\lora\v2d_pause_test.log'
$S = 'D:\studio_media\logs\lora\v2d_pause_test_status.jsonl'; $here = 'D:\youtube_channel\pipeline\lora'
$scores = 'D:\studio_media\logs\lora\kf_scores_v2d.jsonl'
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$base = @{ '700401' = 0.8743; '700403' = 0.9173 }
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
function Status($o) { ($o | ConvertTo-Json -Compress -Depth 5) | Out-File -Append -Encoding utf8 $S }
function CkName($seg, $ep) { if ($seg -eq 0) { "LEmosh_edit2511_v2d-{0:D6}" -f $ep } else { "LEmosh_edit2511_v2d_from$seg-{0:D6}" -f ($ep - $seg) } }
function Trainers { Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train_qwen_edit\.py' -and $_.CommandLine -match 'edit2511_v2d' } }

function Wait-State($name) {
  $sd = "$d\$name-state"
  while ($true) {
    if ((Test-Path "$d\$name.safetensors") -and (Test-Path "$sd\random_states_0.pkl") -and (Test-Path "$sd\optimizer.bin")) {
      $s1 = (Get-ChildItem $sd | Measure-Object Length -Sum).Sum; [Threading.Thread]::Sleep(60000)
      $s2 = (Get-ChildItem $sd | Measure-Object Length -Sum).Sum
      if ($s1 -eq $s2 -and $s2 -gt 800MB) { return $sd }
    }
    if (-not (Trainers)) { return $null }
    [Threading.Thread]::Sleep(30000)
  }
}

function Hands-Test {
  $q = 'D:\studio_media\tmp\kfqa\v3_hands_m4b'
  if (Test-Path $q) { Log 'hands test folder exists; scoring only missing rows' } else { New-Item -ItemType Directory -Force $q | Out-Null }
  Copy-Item 'D:\studio_media\tmp\kfqa\v3_v2c_e8\kf_s700401_h1_x_n_v2c8_00001_.png' "$q\pos_kf_s700401_v2c8_00001_.png" -ErrorAction SilentlyContinue
  Copy-Item 'D:\studio_media\tmp\kfqa\v3_lora4\kf_s700401_h1_x_n_00001_.png' "$q\neg_kf_s700401_current_00001_.png" -ErrorAction SilentlyContinue
  Set-Location 'D:\youtube_channel\pipeline\model_refresh'
  & $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_hands_m4b' --out 'D:\studio_media\logs\lora\hands_m4b_scores.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
  Set-Location $here
  & $py -I hands_m4b_report.py 'D:\studio_media\logs\lora\hands_m4b_scores.jsonl' 'D:\studio_media\logs\lora\hands_m4b_test.jsonl' 2>&1 | Out-File -Append -Encoding utf8 $L
  Log 'hands test done'
}

function Eval-Ckpt($ep, $file) {
  $have = @(Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2d$($ep)_00001_.png").Count
  if ($have -ge 2) { Log "epoch $ep keyframes already made (card 1); scoring only" } else { Render-Card0 $ep $file }
  Score-Ckpt $ep
}

function Render-Card0($ep, $file) {
  $srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
    -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
      '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
      '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
      '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
    -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
  $ok = $false
  for ($i = 0; $i -lt 90; $i++) { [Threading.Thread]::Sleep(5000); try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
  Log "epoch $ep server up=$ok"
  Set-Location $here
  if ($ok) { & $py -I kf_two_chars.py --port 8196 --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora $file --mtag "v2d$ep" 2>&1 | Out-File -Append -Encoding utf8 $L }
  Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; [Threading.Thread]::Sleep(5000)
}

function Score-Ckpt($ep) {
  $q = "D:\studio_media\tmp\kfqa\v3_v2d_e$ep"; New-Item -ItemType Directory -Force $q | Out-Null
  $imgs = Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2d$($ep)_00001_.png"
  foreach ($im in $imgs) { Copy-Item $im.FullName $q }
  Set-Location 'D:\youtube_channel\pipeline\model_refresh'
  & $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob "v3_v2d_e$ep" --out $scores --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
  Set-Location $here
  $env:CUDA_VISIBLE_DEVICES = '0'
  $pv = 'D:\studio_media\tmp\kfqa\v2d_preview'
  & $mus -I ckpt_preview_rim.py --scores $scores --out "$pv\rim.jsonl" --zoom-dir "$pv\zoom" @($imgs | ForEach-Object { $_.FullName }) 2>&1 | Out-File -Append -Encoding utf8 $L
  & $py -I ckpt_preview_clip.py "$pv\rim.jsonl" "$pv\clip.jsonl" 2>&1 | Out-File -Append -Encoding utf8 $L
  Remove-Item Env:\CUDA_VISIBLE_DEVICES
  & $py -I hands_m4b_report.py $scores 2>&1 | Out-File -Append -Encoding utf8 $L
  Set-Location $here
  $res = @{}
  foreach ($seed in '700401', '700403') {
    $qa = Get-Content $scores -ErrorAction SilentlyContinue | ForEach-Object { $_ | ConvertFrom-Json } |
      Where-Object { $_.lead -eq 'mosh' -and $_.model -eq "kf_s$($seed)_h1_x_n_v2d$($ep)_00001_" } | Select-Object -Last 1
    $hq = Get-Content $scores -ErrorAction SilentlyContinue | ForEach-Object { $_ | ConvertFrom-Json } |
      Where-Object { $_.lead -eq 'hollis' -and $_.model -eq "kf_s$($seed)_h1_x_n_v2d$($ep)_00001_" } | Select-Object -Last 1
    $rim = Get-Content "$pv\rim.jsonl" -ErrorAction SilentlyContinue | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $_.image -like "*kf_s$($seed)_h1_x_n_v2d$($ep)_00001_.png" } | Select-Object -Last 1
    $res[$seed] = @{ verdict = $qa.verdict; clip = $qa.c3_clip; clip_base = $base[$seed]; rim = $rim.rim_peak.mean; rim_share = $rim.rim_peak.share_over_5
      checks = "$($qa.check1)/$($qa.check3)/$($qa.check4)/$($qa.check5)/$($qa.check6)"; c5 = $qa.check5_fails; c6 = $qa.check6_fails
      hollis = $hq.verdict; hollis_c6 = $hq.check6_fails; hollis_clip = $hq.c3_clip }
  }
  $auto = $true; $hold = $true
  foreach ($seed in '700401', '700403') { $r = $res[$seed]
    if ($r.verdict -ne 'PASS' -or $null -eq $r.clip -or [double]$r.clip -lt ($base[$seed] - 0.01)) { $auto = $false }
    if ($null -eq $r.rim -or [double]$r.rim -gt 0.60) { $hold = $false } }
  return @{ auto_pass = $auto; hold = ($auto -and $hold); seeds = $res; images = $imgs.Count }
}

function Resume($ep, $statedir) {
  $out = "$d\launcher_v2d_from$ep"
  $p = Start-Process -PassThru -WindowStyle Hidden -FilePath $mus -WorkingDirectory $here -ArgumentList '-I', "$here\train_qwen_edit.py",
    '--lead','mosh','--gpu','0','--dataset','dataset_v2d_qa','--outdir','edit2511_v2d','--cachedir','cache_edit2511_v2d',
    '--tag',"v2d_from$ep",'--task','JAY-168','--epochs',"$($Total - $ep)",'--resume',$statedir,'--skip_cache','--skip_sha','--keep_all_states',
    '--note',"resumed_segment_from_true_epoch_${ep}_AD_ac37b538" `
    -RedirectStandardOutput "$out.out.log" -RedirectStandardError "$out.err.log"
  Log "resumed from $statedir as v2d_from$ep (pid $($p.Id))"
  $tl = "$d\train_v2d_from$ep.log"; $t0 = Get-Date
  while (((Get-Date) - $t0).TotalMinutes -lt 25) {
    [Threading.Thread]::Sleep(30000)
    $last = Get-Content $tl -Tail 1 -ErrorAction SilentlyContinue
    if ($last -match 'steps:.*\s[1-9]\d*/\d+ \[') { Log "resume OK: $($last.Substring([math]::Max(0, $last.Length - 90)))"; return $true }
    if (-not (Get-Process -Id $p.Id -ErrorAction SilentlyContinue)) { break }
  }
  Log "RESUME FAILED for v2d_from$ep (see $tl)"; Status @{ epoch = $ep; status = 'RESUME_FAILED'; log = $tl }; return $false
}

Log "pause-test start (segment start $Start, epochs $($Epochs -join ','), total $Total)"
$seg = $Start
if ($Card1) {
  foreach ($ep in $Epochs) {
    $name = CkName $seg $ep
    Log "card1 mode: waiting for $name (true epoch $ep); training is not paused"
    $sd = Wait-State $name
    if (-not $sd) { Log "trainer gone before epoch $ep state"; Status @{ epoch = $ep; status = 'TRAINER_GONE' }; break }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$here\card1_kf_render.ps1" -File "$name.safetensors" -Tag "v2d$ep"
    $n = @(Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_v2d$($ep)_00001_.png").Count
    Log "card1 render epoch $ep images=$n"
    Status @{ epoch = $ep; status = 'CARD1_RENDERED'; images = $n; file = "$d\$name.safetensors"; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
  }
  $final = 'LEmosh_edit2511_v2d'
  Log "card1 mode: waiting for the final $final (true epoch $Total)"
  while (-not (Test-Path "$d\$final.safetensors") -or (Trainers)) { if (-not (Trainers) -and -not (Test-Path "$d\$final.safetensors")) { Log 'trainer gone, no final'; Status @{ epoch = $Total; status = 'TRAINER_GONE' }; exit 1 }; [Threading.Thread]::Sleep(60000) }
  [Threading.Thread]::Sleep(20000)
  # the vision model needs card 1 too: wait for any queued card-1 render (card1.lock, see card1_kf_render.ps1), then hold it
  while ($true) { try { $script:lockfs = [IO.File]::Open('D:\studio_media\tmp\card1.lock', 'OpenOrCreate', 'ReadWrite', 'None'); break } catch { [Threading.Thread]::Sleep(20000) } }
  Log 'card1 lock held for QA'
  Hands-Test
  foreach ($ep in $Epochs) {
    $name = CkName $seg $ep
    $r = Eval-Ckpt $ep "$name.safetensors"
    Status @{ epoch = $ep; file = "$d\$name.safetensors"; auto_pass = $r.auto_pass; hold = $r.hold; images = $r.images; seeds = $r.seeds; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
  }
  $r = Eval-Ckpt $Total "$final.safetensors"
  Status @{ epoch = $Total; file = "$d\$final.safetensors"; auto_pass = $r.auto_pass; hold = $r.hold; images = $r.images; seeds = $r.seeds; status = 'FINAL'; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
  Log 'card1 mode done (all epochs tested)'
  exit 0
}
foreach ($ep in $Epochs) {
  $name = CkName $seg $ep
  Log "waiting for $name (true epoch $ep)"
  $sd = Wait-State $name
  if (-not $sd) { Log "trainer gone before epoch $ep state; stopping"; Status @{ epoch = $ep; status = 'TRAINER_GONE' }; exit 1 }
  foreach ($t in Trainers) { & taskkill /PID $t.ProcessId /T /F 2>&1 | Out-File -Append -Encoding utf8 $L }
  [Threading.Thread]::Sleep(20000)
  Log "paused at epoch $ep ($sd)"
  if ($ep -eq $Epochs[0]) { Hands-Test }
  $r = Eval-Ckpt $ep "$name.safetensors"
  Status @{ epoch = $ep; file = "$d\$name.safetensors"; state = $sd; auto_pass = $r.auto_pass; hold = $r.hold; images = $r.images; seeds = $r.seeds; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
  if ($r.hold) { Log "epoch $ep passes the automatic checks and rim <= 0.60: HOLD for the by-eye 4x check"; Status @{ epoch = $ep; status = 'HOLD' }; exit 0 }
  if (-not (Resume $ep $sd)) { exit 1 }
  $seg = $ep
}
$final = if ($seg -eq 0) { 'LEmosh_edit2511_v2d' } else { "LEmosh_edit2511_v2d_from$seg" }
Log "waiting for the final $final (true epoch $Total)"
while (-not (Test-Path "$d\$final.safetensors") -or (Trainers)) { if (-not (Trainers) -and -not (Test-Path "$d\$final.safetensors")) { Log 'trainer gone, no final'; Status @{ epoch = $Total; status = 'TRAINER_GONE' }; exit 1 }; [Threading.Thread]::Sleep(60000) }
$r = Eval-Ckpt $Total "$final.safetensors"
Status @{ epoch = $Total; file = "$d\$final.safetensors"; auto_pass = $r.auto_pass; hold = $r.hold; images = $r.images; seeds = $r.seeds; status = 'FINAL'; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
Log 'pause-test done (final tested)'
