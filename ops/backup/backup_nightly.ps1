<#
Nightly studio backup, Paperclip data included (JAY-4, 7 Dec 2026). Replaces backup_studio.ps1 for the nightly run.

  Run by hand:
    powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\backup_nightly.ps1
  Options:
    -DryRun     list what would be saved; makes no dump and no snapshot
    -SkipCheck  skip the restic integrity read
    -Prune      apply retention (30 daily, 12 weekly, 12 monthly per tag). OFF unless the owner approved it on JAY-4.

What it does, in order:
  1. Stops if E: or restic is missing.
  2. Makes a fresh Paperclip database dump with Paperclip's own command (paperclipai db:backup). The dump goes into
     Paperclip's own folder data\backups, which Paperclip already keeps for 30 days. This script deletes nothing there.
     A dump is a consistent copy of the database; the live database files are never copied (see paperclip_excludes.txt).
  3. Snapshot tagged "paperclip": paperclip_paths.txt minus paperclip_excludes.txt.
  4. Snapshot tagged "studio": backup_paths.txt minus backup_excludes.txt (same as backup_studio.ps1).
  5. Proves both snapshots can be read back: streams the new dump and asset_register.csv out of the repository
     (restic dump, no temp files) and compares their SHA-256 with the files on disk.
  6. restic check, reading 5 percent of the stored data.
  7. Retention only with -Prune.
  8. Writes D:\studio_media\logs\backup\last_nightly.json and one log per run. Exit 0 = all good, 2 = something failed.

Repository: E:\jaya_studio_backup\restic-repo, no password (as set up on JAY-16). Secrets and keys are excluded for that reason.
#>
[CmdletBinding()]
param([switch]$SkipCheck, [switch]$DryRun, [switch]$Prune)
$ErrorActionPreference = 'Stop'

$Repo   = 'E:\jaya_studio_backup\restic-repo'
$Here   = 'D:\youtube_channel\ops\backup'
$Cache  = 'D:\studio_media\tmp\restic-cache'
$LogDir = 'D:\studio_media\logs\backup'
$Host2  = 'jaya-studio'
$PcData = Join-Path $env:USERPROFILE '.paperclip\instances\default'

if (-not $env:LOCALAPPDATA) { $env:LOCALAPPDATA = Join-Path $env:USERPROFILE 'AppData\Local' }
if (-not $env:APPDATA)      { $env:APPDATA      = Join-Path $env:USERPROFILE 'AppData\Roaming' }

New-Item -ItemType Directory -Force $LogDir, $Cache | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$log   = Join-Path $LogDir "nightly_$stamp.log"
$problems = New-Object System.Collections.Generic.List[string]
function Write-Log([string]$m) { $l = ('{0:s}  {1}' -f (Get-Date), $m); Add-Content -Path $log -Value $l -Encoding UTF8; Write-Output $l }

# Any unexpected error: write it to the log and last_nightly.json, exit 2. A run must never end silently (7 Dec 03:11 run did).
trap {
    $msg = "FAILED with an unexpected error: $($_.Exception.Message) (line $($_.InvocationInfo.ScriptLineNumber))"
    Write-Log $msg
    [ordered]@{ finished = (Get-Date).ToString('s'); ok = $false; problems = @($msg); log = $log } | ConvertTo-Json |
        Set-Content -Path (Join-Path $LogDir 'last_nightly.json') -Encoding UTF8
    exit 2
}

if (-not (Test-Path 'E:\')) { Write-Log 'E: is not available. Nothing was backed up.'; exit 2 }
$restic = (Get-Command restic -ErrorAction SilentlyContinue).Source
if (-not $restic) {
    $restic = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\restic.restic_*\restic.exe') -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $restic) { Write-Log 'restic.exe not found (PATH or winget folder). Nothing was backed up.'; exit 2 }

function Invoke-Restic([string[]]$ResticArgs) {
    $all = @('-r', $Repo, '--insecure-no-password', '--cache-dir', $Cache) + $ResticArgs
    $quoted = ($all | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' '
    $o = Join-Path $env:TEMP "restic_out_$stamp.txt"; $e = Join-Path $env:TEMP "restic_err_$stamp.txt"
    $p = Start-Process -FilePath $restic -ArgumentList $quoted -Wait -PassThru -NoNewWindow -RedirectStandardOutput $o -RedirectStandardError $e
    $out = if (Test-Path $o) { Get-Content $o -Raw } else { '' }
    $err = if (Test-Path $e) { Get-Content $e -Raw } else { '' }
    Add-Content -Path $log -Value ("> restic " + ($ResticArgs -join ' ') + "`r`n" + $out + $err) -Encoding UTF8
    Remove-Item $o, $e -Force -ErrorAction SilentlyContinue   # this run's own capture files
    return @{ Code = $p.ExitCode; Out = $out; Err = $err }
}

# SHA-256 of one file as stored in a snapshot, streamed from 'restic dump' (nothing written to disk).
function Get-SnapshotFileHash([string]$Snap, [string]$ResticPath) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $restic
    $psi.Arguments = "-r `"$Repo`" --insecure-no-password --cache-dir `"$Cache`" dump $Snap `"$ResticPath`""
    $psi.UseShellExecute = $false; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true; $psi.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    $errTask = $p.StandardError.ReadToEndAsync()
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $hash = ($sha.ComputeHash($p.StandardOutput.BaseStream) | ForEach-Object { $_.ToString('X2') }) -join ''
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { Write-Log ("restic dump failed for ${ResticPath}: " + $errTask.Result.Trim()); return $null }
    return $hash
}
# restic stores Windows paths as /C/Users/... (the drive letter becomes the first folder)
function ConvertTo-ResticPath([string]$p) { '/' + $p.Substring(0, 1) + ($p.Substring(2) -replace '\\', '/') }

function Get-SnapshotSummary($r) {
    $s = $null
    foreach ($line in ($r.Out -split "`n")) { if ($line -match '"message_type":"summary"') { $s = $line | ConvertFrom-Json } }
    return $s
}

Write-Log "nightly backup start. repo=$Repo restic=$restic dryrun=$DryRun prune=$Prune"
if (-not (Test-Path (Join-Path $Repo 'config'))) { Write-Log "repository missing at $Repo. Run backup_studio.ps1 once by hand to create it."; exit 2 }

# 2. fresh database dump (Paperclip's own command, into Paperclip's own backup folder)
$dumpFile = $null
if (-not $DryRun) {
    $cli = $null
    $srv = Get-CimInstance Win32_Process -Filter "Name='node.exe'" -ErrorAction SilentlyContinue |
           Where-Object { $_.CommandLine -match '(\S*paperclipai\\dist\\index\.js)"?\s+run' } | Select-Object -First 1
    if ($srv -and $srv.CommandLine -match '"?([^"]*paperclipai\\dist\\index\.js)') { $cli = [IO.Path]::GetFullPath($matches[1]) }
    if (-not $cli -or -not (Test-Path $cli)) {
        $cli = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'npm-cache\_npx\*\node_modules\paperclipai\dist\index.js') -ErrorAction SilentlyContinue |
               Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $cli) { $problems.Add('paperclipai CLI not found: no fresh database dump (older hourly dumps are still saved)'); Write-Log $problems[-1] }
    else {
        # In PowerShell 5.1 with 'Stop', any stderr line from node (a warning) would abort the whole run. Collect it instead.
        $ErrorActionPreference = 'Continue'
        $out = & node $cli db:backup --json 2>&1 | Out-String
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($code -eq 0 -and $out -match '"backupFile":\s*"([^"]+)"') { $dumpFile = $matches[1] -replace '\\\\', '\' }
        if ($dumpFile -and (Test-Path $dumpFile)) { Write-Log ("database dump: $dumpFile ({0:N1} MB)" -f ((Get-Item $dumpFile).Length / 1MB)) }
        else { $dumpFile = $null; $problems.Add("database dump failed (exit $code); older hourly dumps are still saved"); Write-Log $problems[-1]; Add-Content $log $out -Encoding UTF8 }
    }
}

# 3 + 4. snapshots: paperclip first, studio last (so 'latest' without a tag stays the studio snapshot for mark_backed_up.py)
$snaps = [ordered]@{}
foreach ($set in @(@{ Tag = 'paperclip'; Paths = 'paperclip_paths.txt'; Excl = 'paperclip_excludes.txt' },
                   @{ Tag = 'studio';    Paths = 'backup_paths.txt';    Excl = 'backup_excludes.txt' })) {
    $a = @('backup', '--files-from', (Join-Path $Here $set.Paths), '--exclude-file', (Join-Path $Here $set.Excl),
           '--tag', $set.Tag, '--host', $Host2, '--json')
    if ($DryRun) { $a += '--dry-run' }
    $r = Invoke-Restic $a
    $s = Get-SnapshotSummary $r
    if (($r.Code -ne 0 -and $r.Code -ne 3) -or -not $s) { $problems.Add("$($set.Tag) snapshot failed (exit $($r.Code))"); Write-Log $problems[-1]; continue }
    if ($r.Code -eq 3) { $problems.Add("$($set.Tag) snapshot: some files could not be read (see log)"); Write-Log $problems[-1] }
    if ($DryRun) { Write-Log ("dry run {0}: {1} files, {2:N1} MB would be read" -f $set.Tag, $s.total_files_processed, ($s.total_bytes_processed / 1MB)); continue }
    $snaps[$set.Tag] = @{ id = $s.snapshot_id; files = $s.total_files_processed; bytes = $s.total_bytes_processed; added = $s.data_added }
    Write-Log ("{0} snapshot {1}: {2} files, {3} new, {4} changed, {5:N1} MB read, {6:N1} MB added" -f $set.Tag, $s.snapshot_id.Substring(0, 8),
               $s.total_files_processed, $s.files_new, $s.files_changed, ($s.total_bytes_processed / 1MB), ($s.data_added / 1MB))
}
if ($DryRun) { Write-Log 'dry run done'; return }

# 5. read-back test
$readback = [ordered]@{}
$tests = @()
if ($snaps.Contains('paperclip') -and $dumpFile) { $tests += @{ Snap = $snaps['paperclip'].id; File = $dumpFile } }
if ($snaps.Contains('studio')) { $tests += @{ Snap = $snaps['studio'].id; File = 'D:\youtube_channel\asset_register.csv' } }
foreach ($t in $tests) {
    $stored = Get-SnapshotFileHash $t.Snap (ConvertTo-ResticPath $t.File)
    $live = (Get-FileHash $t.File -Algorithm SHA256).Hash
    $ok = ($stored -and $stored -eq $live)
    $readback[(Split-Path $t.File -Leaf)] = $ok
    Write-Log ("read-back {0}: {1}" -f (Split-Path $t.File -Leaf), $(if ($ok) { 'identical to the file on disk' } elseif ($stored) { 'DIFFERENT (file may have changed since the snapshot)' } else { 'could not be read' }))
    if (-not $ok) { $problems.Add("read-back failed: $($t.File)") }
}

# 6. integrity
$checkOk = $null
if (-not $SkipCheck) {
    $c = Invoke-Restic @('check', '--read-data-subset=5%')
    $checkOk = ($c.Code -eq 0)
    Write-Log ("restic check (5 percent of data read): " + $(if ($checkOk) { 'OK' } else { 'FAILED: see log' }))
    if (-not $checkOk) { $problems.Add('restic check failed') }
}

# 7. retention (only when approved and asked for)
$pruned = $false
if ($Prune) {
    foreach ($tag in 'paperclip', 'studio') {
        $f = Invoke-Restic @('forget', '--tag', $tag, '--host', $Host2, '--keep-daily', '30', '--keep-weekly', '12', '--keep-monthly', '12', '--prune')
        Write-Log ("retention ${tag}: " + $(if ($f.Code -eq 0) { 'applied' } else { 'FAILED (exit ' + $f.Code + ')' }))
        if ($f.Code -ne 0) { $problems.Add("retention failed for $tag") }
    }
    $pruned = $true
} else { Write-Log 'retention: not applied (no -Prune). Nothing was removed from the repository.' }

# 7b. Paperclip key files: they are NOT in this repository. backup_keys.ps1 (run by the owner, with a password) saves them
#     and writes keys_fingerprint.json. Report when they are not backed up yet or have changed since.
$keysState = 'not backed up yet: the owner runs backup_keys.ps1'
$fpFile = Join-Path $LogDir 'keys_fingerprint.json'
if (Test-Path $fpFile) {
    $fp = Get-Content $fpFile -Raw | ConvertFrom-Json
    $now = @{}; Get-ChildItem (Join-Path $PcData 'secrets'), (Join-Path $PcData '.env') -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object { $now[$_.FullName] = (Get-FileHash $_.FullName -Algorithm SHA256).Hash }
    $old = @{}; $fp.files.PSObject.Properties | ForEach-Object { $old[$_.Name] = $_.Value }
    $changed = @($now.Keys | Where-Object { $old[$_] -ne $now[$_] }) + @($old.Keys | Where-Object { -not $now.ContainsKey($_) })
    $keysState = if ($changed.Count -eq 0) { "unchanged since the key backup of $($fp.backed_up)" } else { "Paperclip key files changed since the last key backup ($($changed.Count) file(s)): the owner should run backup_keys.ps1" }
}
Write-Log "keys: $keysState"

# 8. result
$res = [ordered]@{ finished = (Get-Date).ToString('s'); ok = ($problems.Count -eq 0); problems = @($problems); db_dump = $dumpFile; keys = $keysState
                   snapshots = $snaps; readback = $readback; check_ok = $checkOk; pruned = $pruned; repo = $Repo; log = $log }
$res | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $LogDir 'last_nightly.json') -Encoding UTF8
Write-Log ('nightly backup done: ' + $(if ($problems.Count -eq 0) { 'all OK' } else { ($problems -join '; ') }))
if ($problems.Count -gt 0) { exit 2 }
