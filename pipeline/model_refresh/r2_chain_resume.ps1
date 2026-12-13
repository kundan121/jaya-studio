# JAY-83: resume after the 8 Dec 2026 power cut (PC rebooted 16:19; chain 1 died at the start of the Q8+sage run).
# Done before the cut and NOT rerun: Q8 LoRA check, Qwen-Image-2.1 EVAL stills, DINOv3 (A4).
# 1) wait for the fp8 low-noise expert  2) start our 8193 WITH sage  3) Wan Q8+sage (v1), fp8+sage+CFG split (v1), Q8 two-character (v3)
#    (Q8 + CFG split is skipped: GGUF cannot be cloned by MultiGPU_WorkUnits, already shown)
# 4) hand over to chain 3 (LTX-2.5 + Refine-Details, no sage), which waits for the gated download.
param([int]$WaitDlPid = 0, [int]$WaitFp8Pid = 0)
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
$M = 'C:\work\studio_media_r2\models'
"$(Get-Date -Format s) resume chain start (after power cut)" | Out-File -Append "$L\r2_chain.log"
& "$mr\start_r2.ps1" -Gpus '0,1' -Port 8193 *>> "$L\r2_chain.log"
for ($i = 0; $i -lt 100; $i++) { try { $null = Invoke-RestMethod http://127.0.0.1:8193/system_stats -TimeoutSec 2; break } catch { Start-Sleep 3 } }
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_q8_sage_720p *>> "$L\r2_vid_8193_q8_sage.log"
if ($WaitFp8Pid) { while (Get-Process -Id $WaitFp8Pid -ErrorAction SilentlyContinue) { Start-Sleep 30 } }
if (Test-Path "$M\diffusion_models\wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors.verified") {
  "$(Get-Date -Format s) chain2 start" | Out-File -Append "$L\r2_chain.log"
  & $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --only wan22_fp8_cfgsplit_sage_720p *>> "$L\r2_vid_8193_fp8split.log"
} else { "$(Get-Date -Format s) fp8 low-noise not verified; fp8 split skipped" | Out-File -Append "$L\r2_chain.log" }
& $py -I -X utf8 "$mr\video_tests_r2.py" --port 8193 --tests v3_two_chars --only wan22_q8_720p *>> "$L\r2_vid_8193_q8_v3.log"
"$(Get-Date -Format s) resume chain done; starting chain3" | Out-File -Append "$L\r2_chain.log"
& "$mr\r2_chain3.ps1" -WaitDlPid $WaitDlPid
