# Like chain_extra.ps1 but each step carries its own --takes value (JAY-16, 1 Dec 2026 re-rolls).
# usage: powershell -NoProfile -File chain_takes.ps1 -Lead hollis -Port 8188 -Steps "again:expr_08_sleepy:3,turn:turn_back:4" -Out D:\...\x.out
# Step = <set>:<view tag>:<total takes wanted>. pass2.py counts the takes already on disk (have()) and renders only the missing ones.
param(
    [Parameter(Mandatory = $true)][string]$Lead,
    [Parameter(Mandatory = $true)][int]$Port,
    [Parameter(Mandatory = $true)][string]$Steps,
    [Parameter(Mandatory = $true)][string]$Out
)
$py = "D:\studio_media\envs\comfy\python.exe"
"start $(Get-Date -Format 'HH:mm:ss') local  steps: $Steps" | Out-File -FilePath $Out -Encoding utf8
foreach ($s in $Steps.Split(",")) {
    $parts = $s.Split(":")
    $set = $parts[0]; $view = $parts[1]; $takes = $parts[2]
    "step $set / $view / takes=$takes  $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
    & $py -I -X utf8 "D:\youtube_channel\characters\tools\pass2.py" $Lead "$Port" $set --views $view --takes $takes *>> $Out
}
"end $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
