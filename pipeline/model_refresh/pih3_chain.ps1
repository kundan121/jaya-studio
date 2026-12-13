# JAY-9: render the remaining pi-H3 1.5 and H3 Flash FL2VA EVALUATION-ONLY clips on the H3 test server (port 8194, card 0).
# Scoring (score_images.py) needs the vision model on both cards, so it runs later, after the Mosh LoRA frees card 1.
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'
$L = 'C:\work\studio_media_r2\eval_h3\logs\pih3_chain.log'
Set-Location $mr
"$(Get-Date -Format s) start" | Out-File -Append -Encoding utf8 $L
& $py -I pih3_tests_eval.py --port 8194 --model pih3 --tests v1_i2v_hollis --seeds 620202,620203 2>&1 | Out-File -Append -Encoding utf8 $L
& $py -I pih3_tests_eval.py --port 8194 --model pih3 --tests v3_two_chars 2>&1 | Out-File -Append -Encoding utf8 $L
& $py -I pih3_tests_eval.py --port 8194 --model flash_i2v 2>&1 | Out-File -Append -Encoding utf8 $L
"$(Get-Date -Format s) renders done" | Out-File -Append -Encoding utf8 $L
