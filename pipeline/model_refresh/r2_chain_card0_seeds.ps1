# JAY-83 (8 Dec 2026): card 0 is idle while card 1 runs the Refine-Details 4K upscale. Use it for two more seeds of each
# LTX-2.5 shot (distilled + dev; v1 I2V, v2 start/end, v3 two characters), so the LTX vs Wan comparison is not one seed.
# Server 8193 (no sage) is ours; its models run on card 0 (card 1 belongs to 8194 right now).
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
"$(Get-Date -Format s) card0 lane: extra LTX-2.5 seeds 620202,620203 on 8193" | Out-File -Append "$L\r2_chain.log"
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only ltx25_distilled,ltx25_dev --seeds 620202,620203 *>> "$L\r2_vid_8193_ltx25_seeds.log"
"$(Get-Date -Format s) card0 lane done" | Out-File -Append "$L\r2_chain.log"
