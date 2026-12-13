# JAY-83 (8 Dec 2026, owner on JAY-83: "use both GPUs at the same time"): parallel lane on card 1.
# While 8193 (card 0) runs the remaining single-card LTX-2.5 clips, a second server 8194 on card 1 (no sage, like chain3)
# runs the Refine-Details upscales. upscale_tests_r2.py claims each model, so chain3 skips what this lane started.
# Waits for the LTX dev CFG-split take (it uses both cards) to finish first. Stops 8194 at the end so card 1 is free for
# chain4 (fp8 CFG split) and chain5 (QA), which wait for this script.
$py = 'D:\studio_media\envs\comfy\python.exe'; $mr = 'D:\youtube_channel\pipeline\model_refresh'; $L = 'D:\studio_media\logs\model_refresh'
"$(Get-Date -Format s) card1 lane: waiting for ltx25_dev_cfgsplit to finish" | Out-File -Append "$L\r2_chain.log"
while (-not (Select-String -Path "$L\takes.jsonl" -Pattern '"model": "ltx25_dev_cfgsplit"' -Quiet)) { Start-Sleep 20 }
Start-Sleep 20
# 8193 may keep the CFG-split clone resident on card 1: ask it to unload (applied between prompts), then wait for card 1 to empty.
for ($k = 0; $k -lt 60; $k++) {
  try { Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8193/free -ContentType 'application/json' -Body '{"unload_models": true, "free_memory": true}' -TimeoutSec 5 | Out-Null } catch {}
  Start-Sleep 20
  $used = [int](& nvidia-smi --id=1 --query-gpu=memory.used --format=csv,noheader,nounits)
  if ($used -lt 4000) { break }
}
"$(Get-Date -Format s) card1 lane: card 1 at $used MiB, starting 8194" | Out-File -Append "$L\r2_chain.log"
& "$mr\start_r2.ps1" -Gpus '1' -Port 8194 -NoSage *>> "$L\r2_chain.log"
for ($i = 0; $i -lt 100; $i++) { try { $null = Invoke-RestMethod http://127.0.0.1:8194/system_stats -TimeoutSec 2; break } catch { Start-Sleep 3 } }
"$(Get-Date -Format s) card1 lane: Refine-Details upscales on 8194" | Out-File -Append "$L\r2_chain.log"
& $py -I -X utf8 "$mr\upscale_tests_r2.py" --port 8194 --only ltx25_refine_fullhd,ltx25_refine_4k *>> "$L\r2_up_8194_ltx25.log"
$id = [int](Get-Content 'D:\studio_media\logs\comfy_r2_8194.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8194\b') { taskkill /F /T /PID $id | Out-Null }
"$(Get-Date -Format s) card1 lane done (8194 stopped)" | Out-File -Append "$L\r2_chain.log"
