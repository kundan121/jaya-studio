<#
Full restore test (JAY-4, 7 Dec 2026). Restores the latest "paperclip" and "studio" snapshots into a NEW EMPTY folder and proves they
are usable. It never writes to the live folders, the live database or the repository.

  powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\restore_test.ps1
  Options: -Target <new folder> (default D:\studio_media\tmp\jay4_restore_test_<time>; must not exist)
           -PaperclipSnap / -StudioSnap <snapshot id> (default: latest with that tag)

Steps:
  1. restic restore of both snapshots into <Target>\files.
  2. Every restored file is hashed and compared with the live file. A difference counts as a failure only if the live file
     was not modified after the snapshot was taken.
  3. The newest restored Paperclip dump is loaded into a throwaway Postgres (initdb in <Target>\pgdata, port 54399, local only)
     with Paperclip's own restore code (restore_test_db.mjs). The server is stopped afterwards.
  4. If PAPERCLIP_API_KEY is set (agent run), the restored issues, comments and documents are compared with live Paperclip:
     every document not edited since the dump must match byte for byte (SHA-256), and every issue must be there.
  5. Result: D:\studio_media\logs\backup\restore_test_<time>.json. Exit 0 = passed, 2 = failed.
The <Target> folder is left in place (removing it needs the owner's OK).
Removing it later: restic copies C:\Users's Windows permissions onto <Target>\files\C\Users, so a plain delete leaves that empty
folder behind ("Access denied"). Delete the rest, then give your own user full control on that EMPTY folder
(icacls <Target>\files\C\Users /grant <you>:(F)) and delete again. Paths inside can exceed 260 characters: use the \\?\ prefix.
#>
[CmdletBinding()]
param([string]$Target, [string]$PaperclipSnap = 'latest', [string]$StudioSnap = 'latest')
$ErrorActionPreference = 'Stop'
if (-not $env:LOCALAPPDATA) { $env:LOCALAPPDATA = Join-Path $env:USERPROFILE 'AppData\Local' }
if (-not $env:APPDATA)      { $env:APPDATA      = Join-Path $env:USERPROFILE 'AppData\Roaming' }
$Repo = 'E:\jaya_studio_backup\restic-repo'; $Cache = 'D:\studio_media\tmp\restic-cache'; $LogDir = 'D:\studio_media\logs\backup'
$Here = 'D:\youtube_channel\ops\backup'; $Port = 54399
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
if (-not $Target) { $Target = "D:\studio_media\tmp\jay4_restore_test_$stamp" }
if ((Test-Path $Target) -and (Get-ChildItem $Target -Force | Select-Object -First 1)) { throw "$Target is not empty. The restore test only writes into a new empty folder." }
if ($Target -match '^[Cc]:' -or $Target -like 'D:\youtube_channel*') { throw 'Target must be a new folder on the media drive, not C: or the project folder.' }

$restic = (Get-Command restic -ErrorAction SilentlyContinue).Source
if (-not $restic) { $restic = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\restic.restic_*\restic.exe') | Select-Object -First 1 -ExpandProperty FullName }
$npx = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'npm-cache\_npx\*\node_modules\@paperclipai\db\dist\backup-lib.js') | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $restic -or -not $npx) { throw 'restic or the Paperclip db package not found' }
$backupLib = $npx.FullName
$pgBin = Join-Path ($npx.FullName -replace '\\@paperclipai\\db\\dist\\backup-lib\.js$', '') '@embedded-postgres\windows-x64\native\bin'

New-Item -ItemType Directory -Force $Target, $LogDir | Out-Null
# From here on, failures are collected in $fail. (In PowerShell 5.1 'Stop' turns any redirected stderr of restic/initdb into a crash.)
$ErrorActionPreference = 'Continue'
$log = Join-Path $LogDir "restore_test_$stamp.log"
function Write-Log([string]$m) { $l = ('{0:s}  {1}' -f (Get-Date), $m); Add-Content -Path $log -Value $l -Encoding UTF8; Write-Output $l }
$fail = New-Object System.Collections.Generic.List[string]
$base = @('-r', $Repo, '--insecure-no-password', '--cache-dir', $Cache)

# 1. restore
$snapInfo = [ordered]@{}
foreach ($s in @(@{ Tag = 'paperclip'; Id = $PaperclipSnap }, @{ Tag = 'studio'; Id = $StudioSnap })) {
    # restic accepts --tag/--host filters only with 'latest', not with an explicit snapshot id
    $sel = @('snapshots', $s.Id, '--json'); if ($s.Id -eq 'latest') { $sel += @('--tag', $s.Tag, '--host', 'jaya-studio') }
    $meta = & $restic @base @sel 2>$null | ConvertFrom-Json | Select-Object -Last 1
    if (-not $meta) { $fail.Add("no $($s.Tag) snapshot '$($s.Id)'"); Write-Log $fail[-1]; continue }
    $out = & $restic @base restore $meta.id --target (Join-Path $Target 'files') 2>&1 | Out-String
    Add-Content $log $out -Encoding UTF8
    if ($LASTEXITCODE -ne 0) {
        # restic cannot set the timestamp of the restored parent folder (e.g. \C\Users): metadata only, the files are complete.
        $errs = @([regex]::Matches($out, 'ignoring error for ([^:]+): ([^\r\n]*)') | ForEach-Object { $_.Value })
        $real = @($errs | Where-Object { $_ -notmatch 'failed to restore timestamp' })
        if ($errs.Count -gt 0 -and $real.Count -eq 0) { Write-Log ("restore of {0}: warning only, {1} folder timestamp(s) could not be set" -f $s.Tag, $errs.Count) }
        else { $fail.Add("restore of $($s.Tag) $($meta.short_id) failed (exit $LASTEXITCODE)"); Write-Log $fail[-1] }
    }
    $snapInfo[$s.Tag] = @{ id = $meta.short_id; time = [datetime]$meta.time; paths = $meta.paths }
    Write-Log ("restored {0} snapshot {1} taken {2:s}" -f $s.Tag, $meta.short_id, ([datetime]$meta.time))
}

# 2. file comparison
# Restored paths can pass 260 characters (restore-folder prefix + deep Paperclip paths). Get-FileHash in PowerShell 5.1 cannot open
# them, so hash through the \\?\ long-path prefix.
function Get-Sha256([string]$p) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $fs = [IO.File]::OpenRead('\\?\' + $p) } catch { return "unreadable:$p" }
    try { return (($sha.ComputeHash($fs) | ForEach-Object { $_.ToString('X2') }) -join '') } finally { $fs.Close() }
}
$filesRoot = Join-Path $Target 'files'
$cmp = [ordered]@{ restored = 0; identical = 0; changed_since_snapshot = 0; mismatch = 0; live_missing = 0 }
$mismatches = @()
$oldest = ($snapInfo.Values | ForEach-Object { $_.time } | Sort-Object | Select-Object -First 1)
foreach ($f in Get-ChildItem $filesRoot -Recurse -File -Force) {
    $cmp.restored++
    $rel = $f.FullName.Substring($filesRoot.Length + 1)            # e.g. C\Users\Admin\...  or  D\youtube_channel\...
    $live = $rel.Substring(0, 1) + ':' + $rel.Substring(1)
    if (-not (Test-Path -LiteralPath $live)) { $cmp.live_missing++; continue }
    if ((Get-Sha256 $f.FullName) -eq (Get-Sha256 $live)) { $cmp.identical++; continue }
    if ((Get-Item -LiteralPath $live -Force).LastWriteTime -gt $oldest) { $cmp.changed_since_snapshot++ } else { $cmp.mismatch++; $mismatches += $live }
}
Write-Log ("files: {0} restored, {1} identical to live, {2} changed since the snapshot, {3} gone from live, {4} MISMATCH" -f $cmp.restored, $cmp.identical, $cmp.changed_since_snapshot, $cmp.live_missing, $cmp.mismatch)
if ($cmp.mismatch -gt 0) { $fail.Add("$($cmp.mismatch) restored files differ from unchanged live files"); $mismatches | Select-Object -First 20 | ForEach-Object { Write-Log "  mismatch: $_" } }
if ($cmp.restored -eq 0) { $fail.Add('nothing was restored') }

# 3. database
$db = $null; $dumpCreated = $null
$dump = Get-ChildItem (Join-Path $filesRoot 'C\Users\*\.paperclip\instances\default\data\backups\*.sql.gz') -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -Last 1
if (-not $dump) { $fail.Add('no database dump in the restored Paperclip snapshot'); Write-Log $fail[-1] }
else {
    $fs = [IO.File]::OpenRead($dump.FullName); $sr = New-Object IO.StreamReader((New-Object IO.Compression.GZipStream($fs, [IO.Compression.CompressionMode]::Decompress)))
    for ($i = 0; $i -lt 5; $i++) { $l = $sr.ReadLine(); if ($l -match '^-- Created: (\S+)') { $dumpCreated = [datetime]::Parse($matches[1]).ToUniversalTime() } }
    $sr.Close()
    Write-Log ("database dump {0} (created {1:s}Z)" -f $dump.Name, $dumpCreated)
    $pgData = Join-Path $Target 'pgdata'
    & (Join-Path $pgBin 'initdb.exe') -D $pgData -U restoretest -A trust -E UTF8 --no-locale *>> $log
    if ($LASTEXITCODE -ne 0) { $fail.Add('initdb failed'); Write-Log $fail[-1] }
    else {
        # pg_ctl via Start-Process + WaitForExit: a PowerShell redirect or Start-Process -Wait both wait for the started server too,
        # so the call would never return.
        $pgCtl = Join-Path $pgBin 'pg_ctl.exe'
        $st = Start-Process $pgCtl -ArgumentList "-D `"$pgData`" -l `"$(Join-Path $Target 'pg.log')`" -o `"-p $Port -c listen_addresses=127.0.0.1`" -w start" -PassThru -WindowStyle Hidden
        $st.WaitForExit()
        if ($st.ExitCode -ne 0) { $fail.Add('throwaway Postgres did not start (see pg.log)'); Write-Log $fail[-1] }
        else { try {
            $json = & node (Join-Path $Here 'restore_test_db.mjs') $Port $dump.FullName $backupLib 2>> $log
            if ($LASTEXITCODE -ne 0 -or -not $json) { $fail.Add('database restore failed (see log)'); Write-Log $fail[-1] }
            else {
                $db = $json | ConvertFrom-Json
                Write-Log ("database restored in {0:N1} s: {1} tables, {2} companies, {3} agents, {4} issues, {5} comments, {6} documents, {7} document revisions" -f $db.seconds,
                           $db.counts.tables, $db.counts.companies, $db.counts.agents, $db.counts.issues, $db.counts.comments, $db.counts.documents, $db.counts.document_revisions)
                if ($db.counts.issues -lt 1 -or $db.counts.documents -lt 1) { $fail.Add('restored database is empty') }
            }
        } finally { (Start-Process $pgCtl -ArgumentList "-D `"$pgData`" -m fast -w stop" -PassThru -WindowStyle Hidden).WaitForExit(); Write-Log 'throwaway Postgres stopped' } }
    }
}

# 4. compare with live Paperclip
$live = $null
if ($db -and $env:PAPERCLIP_API_KEY -and $env:PAPERCLIP_API_URL -and $env:PAPERCLIP_COMPANY_ID) {
    $api = $env:PAPERCLIP_API_URL
    # Windows PowerShell 5.1 may decode responses with the wrong charset; read raw bytes and decode as UTF-8.
    function Get-Api([string]$path) {
        $wc = New-Object System.Net.WebClient; $wc.Headers.Add('Authorization', "Bearer $env:PAPERCLIP_API_KEY")
        try { $o = ConvertFrom-Json ([Text.Encoding]::UTF8.GetString($wc.DownloadData("$api$path"))) } finally { $wc.Dispose() }
        # PowerShell 5.1 hands a JSON array on as ONE object; unroll it so callers get one item per element.
        if ($o -is [array]) { foreach ($x in $o) { $x } } else { $o }
    }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $live = [ordered]@{ docs_checked = 0; docs_identical = 0; docs_edited_after_dump = 0; docs_mismatch = @(); issues_missing = @(); comment_count_mismatch = @() }
    $liveIssues = Get-Api "/api/companies/$env:PAPERCLIP_COMPANY_ID/issues"
    foreach ($li in $liveIssues) {
        if (([datetime]$li.createdAt).ToUniversalTime() -gt $dumpCreated) { continue }
        $ri = $db.issues | Where-Object { $_.issue -eq $li.identifier }
        if (-not $ri) { $live.issues_missing += $li.identifier; continue }
        $lc = @(Get-Api "/api/issues/$($li.id)/comments" | Where-Object { ([datetime]$_.createdAt).ToUniversalTime() -le $dumpCreated }).Count
        if ($lc -ne $ri.comments) { $live.comment_count_mismatch += "$($li.identifier): live $lc, restored $($ri.comments)" }
        foreach ($lk in @(Get-Api "/api/issues/$($li.id)/documents")) {
            try { $ld = Get-Api "/api/issues/$($li.id)/documents/$($lk.key)" } catch { $live.docs_mismatch += "$($li.identifier)/$($lk.key): could not read live copy"; continue }
            $rd = $db.docs | Where-Object { $_.issue -eq $li.identifier -and $_.key -eq $ld.key }
            $live.docs_checked++
            if (-not $rd) { if (([datetime]$ld.createdAt).ToUniversalTime() -le $dumpCreated) { $live.docs_mismatch += "$($li.identifier)/$($ld.key): missing" }; continue }
            $lh = ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes([string]$ld.body)) | ForEach-Object { $_.ToString('x2') }) -join ''
            if ($lh -eq $rd.sha256) { $live.docs_identical++ }
            elseif (([datetime]$ld.updatedAt).ToUniversalTime() -gt $dumpCreated) { $live.docs_edited_after_dump++ }
            else { $live.docs_mismatch += "$($li.identifier)/$($ld.key)" }
        }
    }
    Write-Log ("live comparison: {0} issues missing, {1} documents checked, {2} identical, {3} edited after the dump, {4} MISMATCH, {5} comment-count differences" -f $live.issues_missing.Count,
               $live.docs_checked, $live.docs_identical, $live.docs_edited_after_dump, $live.docs_mismatch.Count, $live.comment_count_mismatch.Count)
    $live.issues_missing + $live.docs_mismatch + $live.comment_count_mismatch | ForEach-Object { Write-Log "  $_" }
    if ($live.issues_missing.Count -or $live.docs_mismatch.Count -or $live.comment_count_mismatch.Count) { $fail.Add('restored database differs from live Paperclip') }
} elseif ($db) { Write-Log 'live comparison skipped (no Paperclip API key in this shell)' }

$res = [ordered]@{ finished = (Get-Date).ToString('s'); passed = ($fail.Count -eq 0); failures = @($fail); target = $Target; snapshots = $snapInfo
                   files = $cmp; database = $(if ($db) { $db.counts } else { $null }); dump = $(if ($dump) { $dump.Name } else { $null }); live = $live; log = $log }
$res | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $LogDir "restore_test_$stamp.json") -Encoding UTF8
Write-Log ('restore test ' + $(if ($fail.Count -eq 0) { 'PASSED' } else { 'FAILED: ' + ($fail -join '; ') }))
Write-Log "restored copy left in $Target (removing it needs the owner's OK)"
if ($fail.Count -gt 0) { exit 2 }
