<#
Create the nightly studio backup as a Windows scheduled task (JAY-16, 1 Dec 2026).
*** DO NOT RUN WITHOUT THE USER'S OK. *** A scheduled task is a change to the user's Windows settings. The user must approve it first
(question "backup_schedule" on JAY-16). Until then the backup is run by hand with backup_studio.ps1.

  Create:   powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\register_nightly_task.ps1
  Remove:   powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\register_nightly_task.ps1 -Remove
  Run now:  Start-ScheduledTask -TaskName 'Jaya Studio Backup'

What it creates: one task named "Jaya Studio Backup" for the current user, daily at 02:30, running backup_studio.ps1 in a hidden window.
It runs only while that user is logged on (no password is stored), starts as soon as possible if 02:30 was missed (PC off or asleep),
and stops itself after 1 hour. It changes nothing else.
#>
[CmdletBinding()]
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$name = 'Jaya Studio Backup'
if ($Remove) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; "removed task '$name'" } else { "no task named '$name'" }
    return
}
$script = 'D:\youtube_channel\ops\backup\backup_studio.ps1'
if (-not (Test-Path $script)) { throw "missing $script" }
$action  = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$trigger = New-ScheduledTaskTrigger -Daily -At 2:30AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Nightly restic snapshot of D:\youtube_channel to E:\jaya_studio_backup (JAY-16). Remove with register_nightly_task.ps1 -Remove.' | Out-Null
Get-ScheduledTask -TaskName $name | Select-Object TaskName, State, @{n='NextRun';e={ (Get-ScheduledTaskInfo -TaskName $name).NextRunTime }} | Format-List
