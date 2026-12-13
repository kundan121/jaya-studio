# JAY-168 (owner comment f17bd95c, 12 Dec 2026: "use another card as well with power limit 150 W"): make the two test
# keyframes (s700401, s700403, same prompt as the pause tests) on CARD 1 while card 0 trains. ComfyUI on port 8199 under
# card1_guard.py (kills at memory >= 100 C). Optional card1_pace.py (-Pace). No QA here (the vision model needs both cards).
# Writes a JSON summary line to logs\lora\card1_kf_render.jsonl. Existing files are never overwritten (ComfyUI counters).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File card1_kf_render.ps1 -File <lora.safetensors> -Tag <mtag> [-Pace]
# -Seeds: comma list (default the two pause-test seeds). Card-1 jobs hold D:\studio_media\tmp\card1.lock open with no
# sharing for their whole run, so a queued job and the watcher's epoch render never run two servers on port 8199.
# Windows releases the handle when the process ends (no stale locks, and the file is never deleted).
# -Ctrl A|B (JAY-168 fcc126fa): Mosh front control on a flat tone (make_controls_kf.py).
# -Hot/-Cool: pace thresholds (12 Dec 19:30: back-to-back jobs at 150 W without pacing hit the 100 C guard in ~7 min)
param([string]$File, [string]$Tag, [switch]$Pace, [string]$Seeds = '700401,700403', [double]$Hot = 95, [double]$Cool = 88, [string]$Ctrl = '')
$ErrorActionPreference = 'Continue'
$lock = 'D:\studio_media\tmp\card1.lock'
while ($true) {
  try { $script:lockfs = [IO.File]::Open($lock, 'OpenOrCreate', 'ReadWrite', 'None'); break } catch { [Threading.Thread]::Sleep(20000) }
}
$py = 'D:\studio_media\envs\comfy\python.exe'
$L = 'D:\studio_media\logs\lora\card1_kf_render.log'; $tools = 'D:\youtube_channel\pipeline\tools'
$guardLog = "D:\studio_media\logs\lora\card1_guard_$Tag.jsonl"
$x = 'Her cardigan is the same evenly lit mid forest green as in image 1, not darkened or yellowed by the warm hallway light.'
function Log($m) { "$(Get-Date -Format s) [$Tag] $m" | Out-File -Append -Encoding utf8 $L }
if (-not (Get-Process GPU-Z* -ErrorAction SilentlyContinue)) { Log 'GPU-Z not open: not starting'; exit 1 }
$pl = (& nvidia-smi -i 1 --query-gpu=power.limit --format=csv,noheader) -join ''
Log "start file=$File seeds=$Seeds power_limit=$pl pace=$Pace"
$t0 = Get-Date
$srv = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory 'D:\studio_media\comfyui' -FilePath $py `
  -ArgumentList 'main.py','--cuda-device','1','--port','8199','--listen','127.0.0.1',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths.yaml',
    '--extra-model-paths-config','D:\youtube_channel\pipeline\extra_model_paths_lora_ckpt.yaml',
    '--output-directory','D:\studio_media\output\jay9_ckpt','--temp-directory','D:\studio_media\tmp\jay9_ckpt_c1','--disable-auto-launch' `
  -RedirectStandardOutput 'D:\studio_media\logs\comfy_ckpt_8199.out.log' -RedirectStandardError 'D:\studio_media\logs\comfy_ckpt_8199.err.log'
Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList '-I',"$tools\card1_guard.py",$srv.Id,$guardLog,'--limit','100'
if ($Pace) { Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList '-I',"$tools\card1_pace.py",$srv.Id,"D:\studio_media\logs\lora\card1_pace_$Tag.jsonl",'--hot',"$Hot",'--cool',"$Cool" }
$ok = $false
for ($i = 0; $i -lt 60; $i++) { [Threading.Thread]::Sleep(5000); try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8199/system_stats' -TimeoutSec 5 | Out-Null; $ok = $true; break } catch {} }
Log "server up=$ok pid=$($srv.Id)"
Set-Location 'D:\youtube_channel\pipeline\lora'
if ($ok) { & $py -I kf_two_chars.py --port 8199 --no-old --hs 1.0 --seeds $Seeds --extra $x --mosh-lora $File --mtag $Tag @(if ($Ctrl) { '--mosh-ctrl', $Ctrl }) 2>&1 | Out-File -Append -Encoding utf8 $L }
$early = $srv.HasExited
Stop-Process -Id $srv.Id -ErrorAction SilentlyContinue; [Threading.Thread]::Sleep(5000)
$imgs = @(Get-ChildItem 'D:\studio_media\output\jay9_ckpt\kf_two' -Filter "kf_s7004*_n_$($Tag)$(if ($Ctrl) { '_c' + $Ctrl })_0000*.png")
$mins = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
$o = @{ tag = $Tag; seeds = $Seeds; file = $File; power_limit = $pl; pace = [bool]$Pace; minutes = $mins; server_died_early = $early; images = @($imgs | ForEach-Object { $_.FullName }); guard_log = $guardLog; utc = (Get-Date).ToUniversalTime().ToString('s') + 'Z' }
($o | ConvertTo-Json -Compress) | Out-File -Append -Encoding utf8 'D:\studio_media\logs\lora\card1_kf_render.jsonl'
Log "done images=$($imgs.Count) minutes=$mins early_exit=$early"
