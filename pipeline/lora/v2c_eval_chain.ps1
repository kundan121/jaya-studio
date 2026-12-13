# JAY-168 item 4 (Art Director comment 8ff0f0d1): keyframes with the de-fringed Mosh LoRA (edit2511_v2c), same prompt and
# seeds as the halo tests (r4: --no-old --hs 1.0 --extra <cardigan line>, seeds 700401 / 700403), Mosh LoRA at 1.0.
# Renders the final epoch (and epoch 14 for comparison) on card 1 (port 8196), then full QA (prefix KFQA) with the
# production-LoRA baselines kf_s70040x_h1_x_n_00001_ in the same folder. Nothing is overwritten.
# Usage, after training has finished: powershell -File v2c_eval_chain.ps1   Log: D:\studio_media\logs\lora\v2c_eval.log
param([string]$Card = '1')
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\v2c_eval.log'
$ErrorActionPreference = 'Continue'
"$(Get-Date -Format s) start" | Out-File -Append -Encoding utf8 $L
$d = 'D:\studio_media\lora\mosh\edit2511_v2c'
if (-not (Test-Path "$d\LEmosh_edit2511_v2c.safetensors")) { "final LoRA missing" | Out-File -Append -Encoding utf8 $L; exit 1 }
Set-Location 'D:\youtube_channel\pipeline\lora'
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device',$Card,'--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
"$(Get-Date -Format s) server up=$ok" | Out-File -Append -Encoding utf8 $L
if ($ok) {
  $x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
  & $py -I kf_two_chars.py --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora 'LEmosh_edit2511_v2c.safetensors' --mtag v2c 2>&1 | Out-File -Append -Encoding utf8 $L
  if (Test-Path "$d\LEmosh_edit2511_v2c-000014.safetensors") {
    & $py -I kf_two_chars.py --no-old --hs 1.0 --seeds '700401,700403' --extra $x --mosh-lora 'LEmosh_edit2511_v2c-000014.safetensors' --mtag v2c14 2>&1 | Out-File -Append -Encoding utf8 $L
  }
}
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue
"$(Get-Date -Format s) renders done" | Out-File -Append -Encoding utf8 $L
$q = 'D:\studio_media\tmp\kfqa\v3_v2c'; New-Item -ItemType Directory -Force $q | Out-Null
Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter 'kf_s7004*_n_v2c*.png' | Copy-Item -Destination $q
Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter 'kf_s70040[13]_h1_x_n_00001_.png' | Copy-Item -Destination $q
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
& python.exe -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_v2c' --out 'D:\studio_media\logs\lora\kf_scores_v2c.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) ALL DONE (next: edge_halo + 4x zooms of hood/ears/tail, v2c vs production)" | Out-File -Append -Encoding utf8 $L
