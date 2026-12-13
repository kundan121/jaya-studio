# JAY-231 (13 Dec 2026): contact sheet for the Art Director's eye check, same layout as tmp\kfqa\sheets_k403cA
# (frames in name order, 4 per row, each 416x224; 8 frames -> 1664x448). Never overwrites an existing sheet and
# creates no temp files (all frames go to ffmpeg as inputs, joined with xstack).
# usage: make_sheet.ps1 -Frames <png>[,<png>...] -Out <sheet.png> [-Cols 4]
param([string[]]$Frames, [string]$Out, [int]$Cols = 4)
$ff = 'D:\studio_media\tools\ffmpeg\bin\ffmpeg.exe'
if (Test-Path $Out) { throw "exists: $Out" }
$fs = @($Frames | Sort-Object); $n = $fs.Count
$in = @(); foreach ($f in $fs) { $in += '-i'; $in += $f }
$sc = (0..($n - 1) | ForEach-Object { "[${_}:v]scale=416:224[s$_]" }) -join ';'
$lay = (0..($n - 1) | ForEach-Object { "$(($_ % $Cols) * 416)_$([math]::Floor($_ / $Cols) * 224)" }) -join '|'
$fc = "$sc;" + ((0..($n - 1) | ForEach-Object { "[s$_]" }) -join '') + "xstack=inputs=${n}:layout=${lay}:fill=black"
& $ff -v error -y @in -filter_complex $fc -frames:v 1 $Out
"sheet $Out ($n frames)"
