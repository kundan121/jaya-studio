# JAY-107: Continuity QA for the MiniMax H3 EVALUATION-ONLY clips, the same way as round 2 (r2_chain5_qa.ps1):
# every 16th frame -> score_images.py (v1.0 profiles, vision model needs both cards) -> aggregate_h3_eval.py.
# Frames and score files stay under C:\work\studio_media_r2\eval_h3 (licence V.3: evaluation only, never training data).
# The H3 test server (port 8194) must be stopped first so the vision model can load.
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'
$E = 'C:\work\studio_media_r2\eval_h3'; $L = "$E\logs"
"$(Get-Date -Format s) h3 QA start" | Out-File -Append -Encoding utf8 "$L\h3_qa.log"
& $py -I -X utf8 "$mr\extract_frames_h3.py" 2>&1 | Out-File -Append -Encoding utf8 "$L\h3_qa.log"
& $py -I -X utf8 "$mr\score_images.py" --root "$E\vframes" --glob 'v*' --out "$L\video_scores_h3.jsonl" --prefix EVAL_H3 2>&1 | Out-File -Append -Encoding utf8 "$L\h3_qa.log"
& $py -I -X utf8 "$mr\aggregate_h3_eval.py" 2>&1 | Out-File -Encoding utf8 "$L\h3_table.md"
"$(Get-Date -Format s) h3 QA done" | Out-File -Append -Encoding utf8 "$L\h3_qa.log"
