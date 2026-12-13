<#
Studio backup: one restic snapshot of the studio folder into a repository on the E: drive (JAY-16, 1 Dec 2026).

  Run by hand:
    powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\backup_studio.ps1
  Options:  -DryRun (list what would be saved, change nothing)   -SkipCheck (skip the integrity read test)

What it does, in order:
  1. Stops if E: is missing. Creates the repository E:\jaya_studio_backup\restic-repo on first run.
  2. Saves the paths in backup_paths.txt (minus backup_excludes.txt) as one snapshot, tagged "studio".
  3. Restores one file (asset_register.csv) from the new snapshot into a temp folder and compares its SHA-256. This is a real restore test.
  4. Reads back 10 percent of the stored data and checks the repository structure (restic check).
  5. Keeps 30 daily, 12 weekly and 12 monthly snapshots and removes older ones.
  6. Writes the result to D:\studio_media\logs\backup\last_backup.json and one log file per run.

The repository has NO password on purpose (restic --insecure-no-password): there is no credential to store, and the contents are
character art and plain-text registers on the user's own drive. Anyone who can open E:\jaya_studio_backup can read it. If the studio
ever backs up anything private (accounts, tokens, contracts), use a password and a Paperclip secret, never a file.
Restore: see README.md in this folder. Needs the restic.exe that is on PATH (installed with winget).
#>
[CmdletBinding()]
param([switch]$SkipCheck, [switch]$DryRun)
$ErrorActionPreference = 'Stop'

$Repo   = 'E:\jaya_studio_backup\restic-repo'
$Here   = 'D:\youtube_channel\ops\backup'
$Cache  = 'D:\studio_media\tmp\restic-cache'
$LogDir = 'D:\studio_media\logs\backup'
$Host2  = 'jaya-studio'

# Agent shells have no LOCALAPPDATA / APPDATA; some tools then write into the current folder. Set them for child processes.
if (-not $env:LOCALAPPDATA) { $env:LOCALAPPDATA = Join-Path $env:USERPROFILE 'AppData\Local' }
if (-not $env:APPDATA)      { $env:APPDATA      = Join-Path $env:USERPROFILE 'AppData\Roaming' }

if (-not (Test-Path 'E:\')) { throw 'E: is not available. Nothing was backed up.' }
$restic = (Get-Command restic -ErrorAction SilentlyContinue).Source
if (-not $restic) { throw 'restic.exe not found on PATH (it is installed with winget).' }
New-Item -ItemType Directory -Force $LogDir, $Cache | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$log   = Join-Path $LogDir "backup_$stamp.log"

function Write-Log([string]$m) { $l = ('{0:s}  {1}' -f (Get-Date), $m); Add-Content -Path $log -Value $l -Encoding ASCII; Write-Output $l }

# Run restic with an argument list; returns @{Code; Out; Err}. Output also goes to the log.
function Invoke-Restic([string[]]$ResticArgs) {
    $all = @('-r', $Repo, '--insecure-no-password', '--cache-dir', $Cache) + $ResticArgs
    $quoted = ($all | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' '
    $o = Join-Path $env:TEMP "restic_out_$stamp.txt"; $e = Join-Path $env:TEMP "restic_err_$stamp.txt"
    $p = Start-Process -FilePath $restic -ArgumentList $quoted -Wait -PassThru -NoNewWindow -RedirectStandardOutput $o -RedirectStandardError $e
    $out = if (Test-Path $o) { Get-Content $o -Raw } else { '' }
    $err = if (Test-Path $e) { Get-Content $e -Raw } else { '' }
    Add-Content -Path $log -Value ("> restic " + ($ResticArgs -join ' ') + "`r`n" + $out + $err) -Encoding ASCII
    Remove-Item $o, $e -Force -ErrorAction SilentlyContinue
    return @{ Code = $p.ExitCode; Out = $out; Err = $err }
}

Write-Log "backup start. repo=$Repo restic=$restic"

# 1. repository
if (-not (Test-Path (Join-Path $Repo 'config'))) {
    New-Item -ItemType Directory -Force (Split-Path $Repo) | Out-Null
    $r = Invoke-Restic @('init')
    if ($r.Code -ne 0) { throw "restic init failed: $($r.Err)" }
    Write-Log 'repository created'
}

# 2. snapshot
$args2 = @('backup', '--files-from', (Join-Path $Here 'backup_paths.txt'), '--exclude-file', (Join-Path $Here 'backup_excludes.txt'),
           '--tag', 'studio', '--host', $Host2, '--json')
if ($DryRun) { $args2 += '--dry-run' }
$r = Invoke-Restic $args2
if ($r.Code -ne 0 -and $r.Code -ne 3) { throw "restic backup failed (exit $($r.Code)): $($r.Err)" }   # 3 = some files unreadable: reported below
$summary = $null
foreach ($line in ($r.Out -split "`n")) { if ($line -match '"message_type":"summary"') { $summary = $line | ConvertFrom-Json } }
if ($DryRun) { Write-Log ("dry run: " + $summary.total_files_processed + " files, " + $summary.total_bytes_processed + " bytes would be read"); return }
if (-not $summary) { throw 'restic backup gave no summary line' }
$snap = $summary.snapshot_id
Write-Log ("snapshot {0}: {1} files, {2} new, {3} changed, {4:N1} MB read, exit {5}" -f $snap.Substring(0, 8), $summary.total_files_processed, $summary.files_new, $summary.files_changed, ($summary.total_bytes_processed / 1MB), $r.Code)

# 3. real restore test of one file
$restoreDir = Join-Path 'D:\studio_media\tmp' "restore_check_$stamp"
# restic stores Windows paths as /D/youtube_channel/... (drive letter becomes the first folder)
$rr = Invoke-Restic @('restore', $snap, '--target', $restoreDir, '--include', '/D/youtube_channel/asset_register.csv')
$restored = Get-ChildItem $restoreDir -Recurse -Filter 'asset_register.csv' -ErrorAction SilentlyContinue | Select-Object -First 1
$restoreOk = $false
if ($restored) {
    $a = (Get-FileHash $restored.FullName -Algorithm SHA256).Hash
    $b = (Get-FileHash 'D:\youtube_channel\asset_register.csv' -Algorithm SHA256).Hash
    $restoreOk = ($a -eq $b)
    Write-Log ("restore test asset_register.csv: " + $(if ($restoreOk) { 'identical to the live file' } else { 'DIFFERENT from the live file (it may have been edited since the snapshot started)' }))
} else { Write-Log 'restore test: file not found in the restored folder' }
Remove-Item $restoreDir -Recurse -Force -ErrorAction SilentlyContinue

# 4. integrity check
$checkOk = $null
if (-not $SkipCheck) {
    $c = Invoke-Restic @('check', '--read-data-subset=10%')
    $checkOk = ($c.Code -eq 0)
    Write-Log ("restic check (10 percent of data read): " + $(if ($checkOk) { 'OK' } else { 'FAILED: see log' }))
}

# 5. retention
$f = Invoke-Restic @('forget', '--tag', 'studio', '--host', $Host2, '--keep-daily', '30', '--keep-weekly', '12', '--keep-monthly', '12', '--prune')
Write-Log ("retention: " + $(if ($f.Code -eq 0) { 'applied' } else { 'FAILED (exit ' + $f.Code + ')' }))

# 6. result file
$res = [ordered]@{ finished = (Get-Date).ToString('s'); snapshot = $snap; files = $summary.total_files_processed; bytes = $summary.total_bytes_processed;
                   restore_test_ok = $restoreOk; check_ok = $checkOk; repo = $Repo; log = $log }
$res | ConvertTo-Json | Set-Content -Path (Join-Path $LogDir 'last_backup.json') -Encoding ASCII
Write-Log 'backup done'
if (-not $restoreOk -or $checkOk -eq $false) { exit 2 }
