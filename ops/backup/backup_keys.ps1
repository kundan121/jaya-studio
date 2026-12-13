<#
Password-protected backup of Paperclip's key files (JAY-4, 7 Dec 2026; the owner chose this on the JAY-4 card).
Run by the OWNER in their own PowerShell window. restic asks for the password; nobody else sees it and it is never stored on this PC.

    powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\backup_keys.ps1

What it saves: C:\Users\<you>\.paperclip\instances\default\secrets\ (master.key, decision-signing.key, connector file) and .env.
Without master.key, the secrets stored in Paperclip cannot be read after a restore.
Where: E:\jaya_studio_backup\paperclip-keys-repo, a separate restic repository with a password (created on the first run;
restic asks for the new password twice). The main backup (restic-repo) stays password-free and never contains these files.

The keys rarely change, so this is not part of the nightly run. Run it again only when the nightly log says
"Paperclip key files changed since the last key backup".

KEEP THE PASSWORD OUTSIDE THIS PC (password manager or paper). If C: is lost, a password kept only on this PC is lost too,
and without it this backup cannot be opened.

Restore (into a new empty folder, never over the live files):
    restic -r E:\jaya_studio_backup\paperclip-keys-repo restore latest --target D:\studio_media\tmp\keys_restore
#>
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if (-not $env:LOCALAPPDATA) { $env:LOCALAPPDATA = Join-Path $env:USERPROFILE 'AppData\Local' }
$Repo  = 'E:\jaya_studio_backup\paperclip-keys-repo'
$Cache = 'D:\studio_media\tmp\restic-cache'
$Inst  = Join-Path $env:USERPROFILE '.paperclip\instances\default'
$Files = @((Join-Path $Inst 'secrets'), (Join-Path $Inst '.env'))
# Note: PowerShell variable names ignore case, so never reuse this name in another case (7 Dec bug: $fp overwrote $Fp).
$FingerprintFile = 'D:\studio_media\logs\backup\keys_fingerprint.json'

if (-not (Test-Path 'E:\')) { throw 'E: is not available.' }
$restic = (Get-Command restic -ErrorAction SilentlyContinue).Source
if (-not $restic) { $restic = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\restic.restic_*\restic.exe') | Select-Object -First 1 -ExpandProperty FullName }
if (-not $restic) { throw 'restic.exe not found' }
if ($env:RESTIC_PASSWORD -or $env:RESTIC_PASSWORD_FILE -or $env:RESTIC_PASSWORD_COMMAND) { throw 'A RESTIC_PASSWORD variable is set in this window. Close it and use a new window, so the password is typed, not stored.' }
foreach ($f in $Files) { if (-not (Test-Path $f)) { throw "missing $f" } }

# restic runs attached to this window so it can ask for the password. Nothing is redirected or logged.
if (-not (Test-Path (Join-Path $Repo 'config'))) {
    Write-Host "First run: creating $Repo. Choose a strong password; restic asks twice." -ForegroundColor Yellow
    & $restic -r $Repo --cache-dir $Cache init
    if ($LASTEXITCODE -ne 0) { throw 'restic init failed' }
}
Write-Host 'Backing up the key files. Enter the password when asked.' -ForegroundColor Yellow
& $restic -r $Repo --cache-dir $Cache backup @Files --tag paperclip-keys --host jaya-studio
if ($LASTEXITCODE -ne 0) { throw "restic backup failed (exit $LASTEXITCODE)" }
Write-Host 'Checking the key backup. Enter the password again.' -ForegroundColor Yellow
& $restic -r $Repo --cache-dir $Cache check --read-data
if ($LASTEXITCODE -ne 0) { throw 'restic check failed' }

# Fingerprint (SHA-256) of the key files, so the nightly run can tell when they change. A hash of a random key does not reveal the key.
$print = [ordered]@{ backed_up = (Get-Date).ToString('s'); repo = $Repo; files = [ordered]@{} }
Get-ChildItem $Files -Recurse -File -Force | Sort-Object FullName | ForEach-Object { $print.files[$_.FullName] = (Get-FileHash $_.FullName -Algorithm SHA256).Hash }
New-Item -ItemType Directory -Force (Split-Path $FingerprintFile) | Out-Null
$print | ConvertTo-Json | Set-Content $FingerprintFile -Encoding UTF8
Write-Host "Key backup done and checked. Keep the password outside this PC." -ForegroundColor Green
