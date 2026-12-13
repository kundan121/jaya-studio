# Start a pass2.py job set after other pass2.py jobs have finished (JAY-16).
# usage: powershell -NoProfile -File queue_after.ps1 -Lead mosh -Port 8189 -Set poses -Views "a,b" -WaitFor "pass2\.py mosh 8189 (turn|extra)" -Out D:\...\x.out
# -WaitFor is ONE regex matched against the command line of every running python.exe; the set starts when none match.
param(
    [Parameter(Mandatory = $true)][string]$Lead,
    [Parameter(Mandatory = $true)][int]$Port,
    [Parameter(Mandatory = $true)][string]$Set,
    [string]$Views = "",
    [Parameter(Mandatory = $true)][string]$WaitFor,
    [Parameter(Mandatory = $true)][string]$Out
)
$py = "D:\studio_media\envs\comfy\python.exe"
"waiting for: $WaitFor  (started $(Get-Date -Format 'HH:mm:ss') local)" | Out-File -FilePath $Out -Encoding utf8
while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match $WaitFor }) { Start-Sleep -Seconds 20 }
"start $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
$a = @("-I", "-X", "utf8", "D:\youtube_channel\characters\tools\pass2.py", $Lead, "$Port", $Set)
if ($Views) { $a += @("--views", $Views) }
& $py @a *>> $Out
"end $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
