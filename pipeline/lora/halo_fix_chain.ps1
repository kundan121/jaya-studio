# JAY-168 (11 Dec): Mosh halo fix tests + QA re-run under the new rules (check 1 shade branch, H-M3d >= 300 px).
# (ii) Mosh LoRA 0.85 / 0.8 on seeds 700401, 700403; (iii) no-LoRA integrate pass d 0.2 / 0.3 on s700401, s700403.
# Then QA of all new keyframes (tmp\kfqa\v3_halo, prefix KFQA) and the k403 video frames again (prefix JAY9V3K403B).
# Nothing is overwritten. Log: D:\studio_media\logs\lora\halo_fix.log
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'D:\studio_media\logs\lora\halo_fix.log'
$ErrorActionPreference = 'Continue'
"$(Get-Date -Format s) start" | Out-File -Append -Encoding utf8 $L
$in = 'D:\studio_media\comfyui\input\jay9\halo'; New-Item -ItemType Directory -Force $in | Out-Null
Copy-Item 'D:\studio_media\output\jay9_ckpt\kf_two\kf_s700401_h1_x_n_00001_.png' "$in\kf_s700401.png"
Copy-Item 'D:\studio_media\output\jay9_ckpt\kf_two\kf_s700403_h1_x_n_00001_.png' "$in\kf_s700403.png"
Set-Location 'D:\youtube_channel\pipeline\lora'
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','0','--port','8196','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8196.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8196.err.log'
$srv.Id | Out-File -Encoding ascii 'D:\studio_media\logs\comfy_ckpt_8196.pid'
$ok = $false
for ($i = 0; $i -lt 90; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8196/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
"$(Get-Date -Format s) server up=$ok" | Out-File -Append -Encoding utf8 $L
if ($ok) {
  $x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
  foreach ($ms in '0.85','0.8') { & $py -I kf_two_chars.py --no-old --hs 1.0 --ms $ms --seeds '700401,700403' --extra $x 2>&1 | Out-File -Append -Encoding utf8 $L }
  foreach ($s in 's700401','s700403') { foreach ($d in '0.2','0.3') { & $py -I kf_integrate.py --image "jay9/halo/kf_$s.png" --tag $s --denoise $d 2>&1 | Out-File -Append -Encoding utf8 $L } }
}
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue
"$(Get-Date -Format s) renders done" | Out-File -Append -Encoding utf8 $L
$q = 'D:\studio_media\tmp\kfqa\v3_halo'; New-Item -ItemType Directory -Force $q | Out-Null
Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter 'kf_s7004*_n_m*.png' | Copy-Item -Destination $q
Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_int' -Filter '*.png' | Copy-Item -Destination $q
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
& python.exe -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_halo' --out 'D:\studio_media\logs\lora\kf_scores_halo.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) keyframe QA done" | Out-File -Append -Encoding utf8 $L
& python.exe -I score_images.py --root 'D:\studio_media\tmp\kfqa\vframes_k403' --glob 'v3*' --out 'D:\studio_media\logs\lora\v3k403b_scores.jsonl' --prefix JAY9V3K403B 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) ALL DONE" | Out-File -Append -Encoding utf8 $L