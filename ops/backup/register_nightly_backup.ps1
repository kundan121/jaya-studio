<#
Create the nightly backup as a Windows scheduled task (JAY-4, 7 Dec 2026). Supersedes register_nightly_task.ps1 (JAY-16, never run).
*** DO NOT RUN WITHOUT THE OWNER'S OK on JAY-4. *** A scheduled task is a change to Windows settings.

  Create:            powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\register_nightly_backup.ps1
  Create + pruning:  ... register_nightly_backup.ps1 -Prune      (only if the owner approved retention)
  Remove the task:   ... register_nightly_backup.ps1 -Remove
  Run it now:        Start-ScheduledTask -TaskName 'Jaya Studio Nightly Backup'

What it creates: one task "Jaya Studio Nightly Backup" for the current Windows user, daily at 02:30, running backup_nightly.ps1 in a
hidden window. It runs only while that user is logged on (so no Windows password is stored), with normal (not admin) rights. If 02:30
was missed (PC off or asleep) it starts as soon as possible. It stops itself after 1 hour and never runs twice at once.
It changes nothing else.
#>
[CmdletBinding()]
param([switch]$Remove, [switch]$Prune)
$ErrorActionPreference = 'Stop'
$name = 'Jaya Studio Nightly Backup'
if ($Remove) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; "removed task '$name'" } else { "no task named '$name'" }
    return
}
$script = 'D:\youtube_channel\ops\backup\backup_nightly.ps1'
if (-not (Test-Path $script)) { throw "missing $script" }
$arg = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" + $(if ($Prune) { ' -Prune' } else { '' })
$action   = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg
$trigger  = New-ScheduledTaskTrigger -Daily -At 2:30AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
    -Description 'Nightly restic snapshot of Paperclip data and D:\youtube_channel to E:\jaya_studio_backup (JAY-4). Remove with register_nightly_backup.ps1 -Remove.' | Out-Null
Get-ScheduledTask -TaskName $name | Select-Object TaskName, State, @{n = 'NextRun'; e = { (Get-ScheduledTaskInfo -TaskName $name).NextRunTime } }, @{n = 'Runs'; e = { $_.Actions[0].Arguments } } | Format-List
