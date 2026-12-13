# JAY-79: unattended keyframe batch. Renders keyframes (bf16, 4 seeds), frees ComfyUI, runs full Continuity QA on the whole
# jay79_kf folder (checks 1, 3, 4, 5, 6 + the no-extra-characters check; two parallel workers), then the 4x review packets
# (keyframe_packet.py, Art Director rule faa5362a). Already-scored images are skipped by score_images.py.
# Needs the dual-GPU ComfyUI on 8190 (with extra_model_paths_lora_ckpt.yaml) and Ollama (qwen4) for QA.
# Nothing is deleted or overwritten (ComfyUI counters; score/packet files are appended).
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File kf_batch.ps1 -Kf K03a,K04a [-Seeds 4] [-SeedOffset 0] [-Extra TEXT] [-NoRender]
param([string]$Kf = '', [int]$Seeds = 4, [int]$SeedOffset = 0, [string]$Extra = '', [switch]$NoRender, [string]$Order = 'plate-first')
$ErrorActionPreference = 'Continue'
$py = 'D:\studio_media\envs\comfy\python.exe'; $mpy = 'D:\studio_media\envs\musubi\Scripts\python.exe'
$here = 'D:\youtube_channel\pipeline\keyframes'; $mr = 'D:\youtube_channel\pipeline\model_refresh'
$root = 'D:\studio_media\output\mr8190\jay79_kf'; $scores = 'D:\studio_media\logs\continuity_qa\jay79_kf_scores.jsonl'
$log = 'D:\studio_media\logs\jay79_kf_batch.log'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Log "start kf=$Kf seeds=$Seeds offset=$SeedOffset order=$Order norender=$NoRender"
if (-not $NoRender -and $Kf) {
  Set-Location $here
  $a = @('-I', 'e05_keyframes.py', '--kf', $Kf, '--seeds', $Seeds, '--seed-offset', $SeedOffset, '--order', $Order)
  if ($Extra) { $a += @('--extra', $Extra) }
  & $py @a 2>&1 | Out-File -Append -Encoding utf8 $log
  Log 'render done'
}
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --comfy 8190 2>&1 | Out-File -Append -Encoding utf8 $log
Set-Location $mr
$w = @()
foreach ($k in 0, 1) {
  $w += Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList '-I', 'score_images.py', '--root', $root, '--glob', 't*',
    '--out', $scores, '--prefix', 'jay79', '--cast', '--shard', "$k/2" `
    -RedirectStandardOutput "D:\studio_media\logs\jay79_qa_w$k.out.log" -RedirectStandardError "D:\studio_media\logs\jay79_qa_w$k.err.log"
}
$w | Wait-Process
Log 'QA done'
& $py -I 'D:\youtube_channel\pipeline\gpu_release.py' --ollama 2>&1 | Out-File -Append -Encoding utf8 $log
& $mpy -I 'D:\youtube_channel\pipeline\lora\keyframe_packet.py' --scores $scores --out-dir 'D:\studio_media\output\jay79_kf_packets' 2>&1 | Out-File -Append -Encoding utf8 $log
Log 'packets done'
