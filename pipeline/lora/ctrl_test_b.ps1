# JAY-168, 12 Dec 23:55: follow-up to ctrl_test.ps1. The card-1 job (v2c16 ctrl A, 700405/406) made no image: the non-studio
# Ollama model was generating on card 1 at 100 % load, card-1 memory started at 96 C, pacing held the server, and take.py's
# request timed out (23:45). This waits for ctrl_test.ps1 to finish, then makes the two images on CARD 0 and scores them
# into the same files (score_images.py appends; rim/clip re-run on all 16 images to new files rim_all/clip_all).
param([int]$WaitPid = 0)
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mus = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$here = 'D:\youtube_channel\pipeline\lora'; $L = 'D:\studio_media\logs\lora\ctrl_test.log'
$out = 'D:\studio_media\output\jay9_ckpt\kf_two'; $scores = 'D:\studio_media\logs\lora\kf_scores_ctrl.jsonl'
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$V2C = 'LEmosh_edit2511_v2c_from14.safetensors'
function Log($m) { "$(Get-Date -Format s) [b] $m" | Out-File -Append -Encoding utf8 $L }
if ($WaitPid) { try { (Get-Process -Id $WaitPid -ErrorAction Stop).WaitForExit() } catch {} }
Log 'start (card 0: v2c16 ctrl A 700405,700406)'
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196b.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196b.err.log'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { [Threading.Thread]::Sleep(5000); try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
Log "server up=$ok"
Set-Location $here
if ($ok) { & $py -I kf_two_chars.py --port 8196 --no-old --hs 1.0 --seeds '700405,700406' --extra $x --mosh-lora $V2C --mtag v2c16 --mosh-ctrl A 2>&1 | Out-File -Append -Encoding utf8 $L }
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; [Threading.Thread]::Sleep(5000)
$q = 'D:\studio_media\tmp\kfqa\v3_ctrl_b'; New-Item -ItemType Directory -Force $q | Out-Null
foreach ($s in '700405', '700406') { $f = "$out\kf_s$($s)_h1_x_n_v2c16_cA_00001_.png"; if (Test-Path $f) { Copy-Item $f $q } else { Log "MISSING $f" } }
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
& $py -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_ctrl_b' --out $scores --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
Set-Location $here
$imgs = @()
foreach ($s in '700401', '700403', '700405', '700406') {
  foreach ($n in "kf_s$($s)_h1_x_n_00001_.png", "kf_s$($s)_h1_x_n_cA_00001_.png", "kf_s$($s)_h1_x_n_cB_00001_.png", "kf_s$($s)_h1_x_n_v2c16_cA_00001_.png") {
    if (Test-Path "$out\$n") { $imgs += "$out\$n" } } }
$env:CUDA_VISIBLE_DEVICES = '0'
$pv = 'D:\studio_media\tmp\kfqa\ctrl_preview'
& $mus -I ckpt_preview_rim.py --scores $scores --out "$pv\rim_all.jsonl" --zoom-dir "$pv\zoom" @imgs 2>&1 | Out-File -Append -Encoding utf8 $L
& $py -I ckpt_preview_clip.py "$pv\rim_all.jsonl" "$pv\clip_all.jsonl" 2>&1 | Out-File -Append -Encoding utf8 $L
Remove-Item Env:\CUDA_VISIBLE_DEVICES
Log "done images=$($imgs.Count)"
