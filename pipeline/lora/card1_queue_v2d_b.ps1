# JAY-168, 12 Dec 19:35: second card-1 queue. The first one (card1_queue_v2d.ps1) lost every job after 18:31 to the 100 C
# guard (back-to-back renders started warm at 82-86 C and reached 100 C in ~7 min at 150 W). Now with heat pacing
# (hold at 95 C, continue at 88 C) on top of the 150 W cap. Epoch-2 pair first (the watcher scores it after training,
# or renders it on card 0 if it is missing), then one extra seed.
$ErrorActionPreference = 'Continue'
$r = 'D:\youtube_channel\pipeline\lora\card1_kf_render.ps1'; $L = 'D:\studio_media\logs\lora\card1_kf_render.log'
function Log($m) { "$(Get-Date -Format s) [queue-b] $m" | Out-File -Append -Encoding utf8 $L }
function Job($file, $tag, $seeds) { Log "job $tag $seeds (paced 95/88)"; & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $r -File $file -Tag $tag -Seeds $seeds -Pace -Hot 95 -Cool 88 }
Job 'LEmosh_edit2511_v2d-000002.safetensors' 'v2d2' '700401,700403'
Job 'LEmosh_edit2511_v2d-000002.safetensors' 'v2d2x' '700405'
Log 'queue-b done'
