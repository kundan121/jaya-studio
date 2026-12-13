# Run several pass2.py view jobs one after another on one ComfyUI port (JAY-16 load balancing).
# usage: powershell -NoProfile -File chain_extra.ps1 -Lead hollis -Port 8189 -Steps "poses:pose_10_lying,poses:pose_11_celebrating,mouth:mouth_rest-smile" -Out D:\...\x.out
# Each step is <set>:<view tag>. pass2.py checks have() when a step starts, so a view the other GPU's driver already finished is skipped.
# Steps run in the order given; put the views the other driver reaches LAST first, so the two drivers meet in the middle.
param(
    [Parameter(Mandatory = $true)][string]$Lead,
    [Parameter(Mandatory = $true)][int]$Port,
    [Parameter(Mandatory = $true)][string]$Steps,
    [Parameter(Mandatory = $true)][string]$Out
)
$py = "D:\studio_media\envs\comfy\python.exe"
"start $(Get-Date -Format 'HH:mm:ss') local  steps: $Steps" | Out-File -FilePath $Out -Encoding utf8
foreach ($s in $Steps.Split(",")) {
    $set, $view = $s.Split(":", 2)
    "step $set / $view  $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
    & $py -I -X utf8 "D:\youtube_channel\characters\tools\pass2.py" $Lead "$Port" $set --views $view *>> $Out
}
"end $(Get-Date -Format 'HH:mm:ss') local" | Out-File -FilePath $Out -Encoding utf8 -Append
