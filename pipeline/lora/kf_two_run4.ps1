# JAY-9 11 Dec: round 4 of the two-character keyframe, --no-old (no narrow-Mosh composition reference), Hollis LoRA 1.0 + cardigan line.
# Then QA copies to tmp\kfqa\v3_lora4 and score_images (prefix KFQA, log logs\lora\kf_scores4.jsonl).
& 'D:\youtube_channel\pipeline\lora\kf_two_chain.ps1' --no-old --seeds '700401,700402,700403,700404' --hs 1.0 --extra 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
$L = 'D:\studio_media\logs\lora\kf_two.log'
$d = 'D:\studio_media\tmp\kfqa\v3_lora4'; New-Item -ItemType Directory -Force $d | Out-Null
Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter 'kf_s7004*_n_*.png' | Copy-Item -Destination $d
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
& python.exe -I score_images.py --root 'D:\studio_media\tmp\kfqa' --glob 'v3_lora4' --out 'D:\studio_media\logs\lora\kf_scores4.jsonl' --prefix KFQA 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) kf_two round4 QA done" | Out-File -Append -Encoding utf8 $L