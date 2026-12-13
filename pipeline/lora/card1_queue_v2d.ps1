# JAY-168 (owner comment a4718662, 12 Dec 2026: "Card 1 became idle again"): keep card 1 busy through the v2d run with
# extra test seeds, so the rim / identity comparison does not rest on 2 seeds only (s700401 shows the rim, s700403 not).
# Same prompt and settings as the pause tests; new seeds 700405, 700406 for every LoRA version being compared.
# Order: A (fills the gap before epoch 2) -> wait for the watcher's epoch-2 render (it has priority) -> B, C, D.
# Each image ~24 min on card 1 at 150 W. card1_kf_render.ps1 serialises on card1.lock; the watcher takes the lock for
# QA when training ends, so D waits at most until then.
$ErrorActionPreference = 'Continue'
$r = 'D:\youtube_channel\pipeline\lora\card1_kf_render.ps1'; $S = 'D:\studio_media\logs\lora\v2d_pause_test_status.jsonl'
$L = 'D:\studio_media\logs\lora\card1_kf_render.log'
function Log($m) { "$(Get-Date -Format s) [queue] $m" | Out-File -Append -Encoding utf8 $L }
function Job($file, $tag, $seeds) { Log "job $tag $seeds"; & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $r -File $file -Tag $tag -Seeds $seeds }
Job 'LEmosh_edit2511_v2c_from14.safetensors' 'v2c16x' '700405'
$t0 = Get-Date
while (((Get-Date) - $t0).TotalMinutes -lt 120) {
  if (Get-Content $S -ErrorAction SilentlyContinue | Select-String -SimpleMatch '"CARD1_RENDERED"' | Where-Object { $_.Line -match '"epoch":\s*2' }) { break }
  [Threading.Thread]::Sleep(30000)
}
Log 'epoch-2 render seen (or 120 min passed); continuing'
Job 'LEmosh_edit2511_v2d-000002.safetensors' 'v2d2x' '700405,700406'
Job 'LEmosh_edit2511_ws2.safetensors' 'prodx' '700405,700406'
Job 'LEmosh_edit2511_v2c_from14.safetensors' 'v2c16x' '700406'
Log 'queue done'
