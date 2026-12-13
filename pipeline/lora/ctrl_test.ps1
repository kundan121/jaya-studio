# JAY-168 (Art Director comment fcc126fa, 12 Dec 2026): keyframe-time control test, no training.
# Mosh's front control (image 2) on the grey Bible sheet (baseline) vs re-cut on flat A #6E7881 / B #C9B98F (make_controls_kf.py).
# Production LoRA: baseline + A + B on seeds 700401/403/405/406 (baseline 401/403 already exist from 11 Dec); v2c e16: A only.
# Card 1 (150 W, paced, guarded) makes v2c16 A 700405/406; card 0 makes the other 12. Then QA (qwen4, both cards) on all 16,
# the Mosh sleeve question test (M-O2d) on v2d e2 / v2c e16 s700401, rim number + 4x crops, CLIP.
# Nothing is overwritten (ComfyUI counters; QA copies go to new tmp folders). Log: logs\lora\ctrl_test.log
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$here = 'D:\youtube_channel\pipeline\lora'; $L = 'D:\studio_media\logs\lora\ctrl_test.log'
$out = 'D:\studio_media\output\jay9_ckpt\kf_two'; $scores = 'D:\studio_media\logs\lora\kf_scores_ctrl.jsonl'
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$V2C = 'LEmosh_edit2511_v2c_from14.safetensors'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $L }
Log 'start'

# --- card 1 (background) ---
$c1 = Start-Process -PassThru -WindowStyle Hidden -FilePath powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"$here\card1_kf_render.ps1",'-File',$V2C,'-Tag','v2c16','-Ctrl','A','-Seeds','700405,700406','-Pace','-Hot','95','-Cool','88'
Log "card1 job pid=$($c1.Id)"

# --- card 0 ---
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { [Threading.Thread]::Sleep(5000); try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
Log "card0 server up=$ok"
Set-Location $here
function R0([string[]]$extraArgs, $seeds) {
  Log "card0 render $($extraArgs -join ' ') seeds=$seeds"
  & $py -I kf_two_chars.py --port 8196 --no-old --hs 1.0 --seeds $seeds --extra $x @extraArgs 2>&1 | Out-File -Append -Encoding utf8 $L
}
if ($ok) {
  R0 @('--mosh-ctrl', 'A') '700401,700403,700405,700406'
  R0 @('--mosh-ctrl', 'B') '700401,700403,700405,700406'
  R0 @() '700405,700406'
  R0 @('--mosh-lora', $V2C, '--mtag', 'v2c16', '--mosh-ctrl', 'A') '700401,700403'
}
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; [Threading.Thread]::Sleep(5000)
Log 'card0 renders done; waiting for card 1'
$c1.WaitForExit()
Log 'card1 done'

# --- QA ---
$q = 'D:\studio_media\tmp\kfqa\v3_ctrl'; New-Item -ItemType Directory -Force $q | Out-Null
$names = @()
foreach ($s in '700401', '700403', '700405', '700406') {
  $names += "kf_s$($s)_h1_x_n_00001_.png", "kf_s$($s)_h1_x_n_cA_00001_.png", "kf_s$($s)_h1_x_n_cB_00001_.png", "kf_s$($s)_h1_x_n_v2c16_cA_00001_.png"
}
$imgs = @()
foreach ($n in $names) { $f = Join-Path $out $n; if (Test-Path $f) { Copy-Item $f $q; $imgs += $f } else { Log "MISSING $n" } }
Log "qa images=$($imgs.Count)"
$qs = 'D:\studio_media\tmp\kfqa\v3_sleeves'; New-Item -ItemType Directory -Force $qs | Out-Null
Copy-Item "$out\kf_s700401_h1_x_n_v2d2_00001_.png" "$qs\pos_kf_s700401_v2d2_00001_.png"
Copy-Item "$out\kf_s700401_h1_x_n_v2c16_00001_.png" "$qs\neg_kf_s700401_v2c16_00001_.png"
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
& $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_sleeves' --out 'D:\studio_media\logs\lora\sleeves_m_o2d_scores.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
Log 'sleeve test scored'
& $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_ctrl' --out $scores --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
Log 'ctrl QA scored'
Set-Location $here
$env:CUDA_VISIBLE_DEVICES = '0'
$pv = 'D:\studio_media\tmp\kfqa\ctrl_preview'; New-Item -ItemType Directory -Force $pv | Out-Null
& $mus -I ckpt_preview_rim.py --scores $scores --out "$pv\rim.jsonl" --zoom-dir "$pv\zoom" @imgs 2>&1 | Out-File -Append -Encoding utf8 $L
& $py -I ckpt_preview_clip.py "$pv\rim.jsonl" "$pv\clip.jsonl" 2>&1 | Out-File -Append -Encoding utf8 $L
Remove-Item Env:\CUDA_VISIBLE_DEVICES
Log 'done'
