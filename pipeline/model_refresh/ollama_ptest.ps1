# JAY-9 11 Dec, owner card 348f6007 (yes_test): Ollama OLLAMA_NUM_PARALLEL test. Same 6 frames (12 rows), 3 workers, P=1 then P=2.
param([string]$Tag)
$t0 = Get-Date
& 'D:\youtube_channel\pipeline\model_refresh\score_parallel.ps1' -Root 'D:\studio_media\tmp\kfqa\ptest' -Glob 'v3_ptest' -Out "D:\studio_media\logs\lora\ptest_$Tag.jsonl" -Prefix "PTEST$Tag" -N 3
"$Tag seconds $([int]((Get-Date) - $t0).TotalSeconds)" | Out-File -Append -Encoding utf8 'D:\studio_media\logs\lora\ptest_timing.log'