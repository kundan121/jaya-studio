# JAY-107: after the H3 renders (h3_tests_eval.py, pid -WaitPid) finish, stop OUR H3 test server on port 8194
# (only if the pid file still points at our ComfyUI with --port 8194) so the vision model can use both cards, then score.
param([Parameter(Mandatory)][int]$WaitPid)
$py = 'D:\studio_media\envs\comfy\python.exe'; $L = 'C:\work\studio_media_r2\eval_h3\logs'
while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) { Start-Sleep 30 }
"$(Get-Date -Format s) renders done; stopping 8194" | Out-File -Append -Encoding utf8 "$L\h3_qa.log"
$id = [int](Get-Content 'D:\studio_media\logs\comfy_h3eval_8194.pid'); $p = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($p -and $p.ExecutablePath -eq $py -and $p.CommandLine -match '--port\s+8194\b') { taskkill /F /T /PID $id | Out-Null }
Start-Sleep 15
& 'D:\youtube_channel\pipeline\model_refresh\score_h3_eval.ps1'
