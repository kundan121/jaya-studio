# JAY-6, 7 Dec 2026: restore the Hollis tabby set, approved by the owner on card 8f6d0c49 (option tabby_restore).
# Moves (never deletes) the stripe-free working files into hollis\_archive_v2_nostripes\, then COPIES the tabby files back
# from hollis\_archive_v1_tabby\ (that archive stays complete). Every action is logged with SHA-256 in the new archive's MOVE_LOG.csv.
# Usage: powershell -NoProfile -File _jay6_restore_tabby.ps1 [-DryRun]
param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
$C = 'D:\youtube_channel\characters'
$H = "$C\hollis"
$V1 = "$H\_archive_v1_tabby"
$V2 = "$H\_archive_v2_nostripes"
$log = New-Object System.Collections.Generic.List[object]

function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function MoveOne($src, $dst) {
    if (Test-Path -LiteralPath $dst) { throw "target exists, stopping: $dst" }
    $h = Sha $src
    if (-not $DryRun) {
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Move-Item -LiteralPath $src -Destination $dst
        if ((Sha $dst) -ne $h) { throw "checksum changed after move: $dst" }
    }
    $log.Add([pscustomobject]@{action = 'move'; from = $src; to = $dst; sha256 = $h })
}
function CopyOne($src, $dst) {
    if (Test-Path -LiteralPath $dst) { throw "target exists, stopping: $dst" }
    $h = Sha $src
    if (-not $DryRun) {
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Copy-Item -LiteralPath $src -Destination $dst
        if ((Sha $dst) -ne $h) { throw "checksum differs after copy: $dst" }
    }
    $log.Add([pscustomobject]@{action = 'copy'; from = $src; to = $dst; sha256 = $h })
}
function MoveTree($dir, $rel) {
    Get-ChildItem -LiteralPath $dir -File -Recurse -Force | ForEach-Object {
        $r = $_.FullName.Substring($dir.Length).TrimStart('\')
        MoveOne $_.FullName "$V2\$rel\$r"
    }
}

if (Test-Path $V2) { throw "$V2 already exists: stopping so nothing is mixed" }

# ---- 1. move the stripe-free working files (nothing deleted) ----
MoveTree "$H\sheets" 'sheets'
MoveTree "$H\refs" 'refs'
MoveTree "$H\model_sheet" 'model_sheet'
MoveTree "$H\creative_pass\sources" 'creative_pass\sources'
MoveTree "$H\creative_pass\kra" 'creative_pass\kra'
foreach ($f in 'hollis_locked_palette.gpl', 'README.txt', 'KRITA_QUICKSTART.txt') { MoveOne "$H\creative_pass\$f" "$V2\creative_pass\$f" }
foreach ($f in 'palette.json', 'landmarks_input.json', 'proportions.json', 'training_manifest.json', 'training_manifest.csv') { MoveOne "$H\$f" "$V2\$f" }
MoveOne "$H\review\palette_stats.json" "$V2\review\palette_stats.json"
Get-ChildItem "$H\bible_draft" -File -Filter *.md | ForEach-Object { MoveOne $_.FullName "$V2\bible_draft\$($_.Name)" }
foreach ($f in 'silhouette_test.jpg', 'silhouette_metrics.json') { MoveOne "$C\review_silhouette\$f" "$V2\review_silhouette\$f" }

# ---- 2. copy the tabby files back (archive v1 stays complete) ----
Get-ChildItem "$V1\sheets" -File -Recurse -Force | ForEach-Object { CopyOne $_.FullName ("$H\sheets\" + $_.FullName.Substring("$V1\sheets\".Length)) }
Get-ChildItem "$V1\refs" -File -Force | ForEach-Object { CopyOne $_.FullName "$H\refs\$($_.Name)" }
Get-ChildItem "$V1\model_sheet" -File -Force | ForEach-Object { CopyOne $_.FullName "$H\model_sheet\$($_.Name)" }
Get-ChildItem "$V1\creative_pass_sources" -File -Force | ForEach-Object { CopyOne $_.FullName "$H\creative_pass\sources\$($_.Name)" }
foreach ($f in 'palette.json', 'landmarks_input.json', 'proportions.json', 'training_manifest.json', 'training_manifest.csv') { CopyOne "$V1\$f" "$H\$f" }

$moves = ($log | Where-Object action -eq 'move').Count; $copies = ($log | Where-Object action -eq 'copy').Count
if (-not $DryRun) {
    $log | Export-Csv -NoTypeInformation -Encoding UTF8 "$V2\MOVE_LOG.csv"
    @"
# Hollis v2 (stripe-free) archive

Moved here on 7 Dec 2026 (nothing deleted) by the Art Director, approved by the owner on JAY-6 (card 8f6d0c49, option tabby_restore).
On 6 Dec 2026 the owner chose to keep Hollis's tabby stripes, so the 30 Nov tabby set was restored as the working set
(copied back from ..\_archive_v1_tabby\, which stays complete). These are the stripe-free drafts of 1 Dec 2026: superseded, not the design.
Every moved file and its SHA-256 is in MOVE_LOG.csv. The stripe-free master stays in ..\master_nostripes\ (untouched).
"@ | Set-Content -Encoding UTF8 "$V2\ARCHIVE_NOTE.md"
}
"{0}: {1} moved, {2} copied" -f ($(if ($DryRun) { 'DRY RUN' } else { 'DONE' })), $moves, $copies
