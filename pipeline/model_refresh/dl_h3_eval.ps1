# JAY-107: downloads MiniMax H3 EVALUATION-ONLY weights (owner, JAY-2 card 34236c3e, 9 Dec 2026)
# into C:\work\studio_media_r2\eval_h3\models, with curl resume, then checks SHA-256 against the HF LFS oid.
# H3 stays EXCLUDED for production (plan 5.2). Never copy these files to D:\studio_media\models.
# Usage: powershell -File dl_h3_eval.ps1 -Set common|flash_int8|native_fp8|pi_h3|flash_fl2va
param([Parameter(Mandatory)][ValidateSet('common','flash_int8','native_fp8','pi_h3','flash_fl2va')][string]$Set)
$ErrorActionPreference = 'Continue'
$root = 'C:\work\studio_media_r2\eval_h3\models'
$co = 'https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/4b53a35191437de05370da548e59aeabe2a5a09a'
$pi = 'https://huggingface.co/Lakonik/pi-H3/resolve/dc5e89e06d898f014f705e6b1108fa5b25f3b396'
$hf = 'https://huggingface.co/VideoRebirthAI/hyperflow-h3-flash/resolve/6834923e1a9ca4d15a2349a622b6677bea1404cb'
$files = @{
  common = @(
    @{u="$co/vae/minimax_h3_video_vae_fp16.safetensors"; d='vae'; s=5207808496; h='7c1f131492e7eddacaac9069a61b81bdd39de5cc96561e677c5eab1cdce5e522'},
    @{u="$co/vae/minimax_h3_audio_vae_fp32.safetensors"; d='vae'; s=605254808; h='8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48'},
    @{u="$co/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors"; d='text_encoders'; s=27141342152; h='bc2ced0fbea64757fa9acddccfc0b3f4819d1dcf1da6c124d690d368be283923'})
  flash_int8 = @(
    @{u="$hf/ref2va_int8_convrot_comfyui/minimax_h3_ref2va_hyperflow_flash_14b-int8_convrot.safetensors"; d='diffusion_models'; s=16433000936; h='38782037e343b49803dec6a912cf66cde54cafcac9e14a34fd4df831a83bcead'})
  native_fp8 = @(
    @{u="$co/diffusion_models/minimax_h3_ref2va_pruned_fp8_scaled.safetensors"; d='diffusion_models'; s=20958205608; h='f86f2f79ebd2d76eb8eeb46091e83982e6ff51d255747e7b16e92834b392b8e9'},
    @{u="$co/loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"; d='loras'; s=1956193000; h='5b9ab5ade15d0775676d01a907268a69a1468dc6033b3b0d3ded5502f3ebb84c'})
  # HyperFlow Flash first-frame (FL2VA) variant, same repo/revision as the tested ref2va file; owner asked on JAY-9 9 Dec 2026 (di7-556-ai copy = identical bytes)
  flash_fl2va = @(
    @{u="$hf/fl2va_int8_convrot_comfyui/minimax_h3_fl2va_hyperflow_flash_14b-int8_convrot.safetensors"; d='diffusion_models'; s=16005009056; h='d38f0c0c46824091fa448cd8f4a68b5d3832317867d5ddc02305eaa650710604'})
  # pi-H3 1.5 eval (owner card ccb85deb on JAY-9, 9 Dec 2026)
  pi_h3 = @(
    @{u="$co/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"; d='diffusion_models'; s=20970379616; h='e889202c41dafb67b10d67b97f0d8541508036a6090af23425a5c2615d03c47a'},
    @{u="$pi/pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors"; d='loras'; s=2192176240; h='107f17aa1b6e4e228f0fdfd7620090546c6b23fdc6a90d515a33dcfff7b7f3a6'})
}
$log = "C:\work\studio_media_r2\eval_h3\logs\dl_h3_eval_$Set.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$rc = 0
foreach ($f in $files[$Set]) {
    $dir = Join-Path $root $f.d; New-Item -ItemType Directory -Force $dir | Out-Null
    $out = Join-Path $dir ([IO.Path]::GetFileName($f.u))
    if (Test-Path "$out.verified") { "$(Get-Date -Format s) already verified $out" | Add-Content $log; continue }
    "$(Get-Date -Format s) start $($f.u)" | Add-Content $log
    for ($i = 1; $i -le 30; $i++) {
        & curl.exe -L --fail -C - --retry 5 --retry-delay 10 -sS -o $out $f.u 2>&1 | Add-Content $log
        $len = if (Test-Path $out) { $fs = [IO.File]::Open($out,'Open','Read','ReadWrite'); $l = $fs.Length; $fs.Close(); $l } else { 0 }
        if ($len -eq $f.s) { break }
        "$(Get-Date -Format s) attempt $i incomplete ($len of $($f.s)), retrying" | Add-Content $log
        Start-Sleep 15
    }
    if ($len -ne $f.s) { "$(Get-Date -Format s) FAILED size $out" | Add-Content $log; $rc = 1; continue }
    $sha = (Get-FileHash $out -Algorithm SHA256).Hash.ToLower()
    if ($sha -eq $f.h) {
        "$(Get-Date -Format s) OK sha256 $sha $out" | Add-Content $log
        Set-Content "$out.verified" $sha -Encoding ascii
    } else { "$(Get-Date -Format s) SHA MISMATCH $sha $out" | Add-Content $log; $rc = 2 }
}
"$(Get-Date -Format s) DONE set=$Set rc=$rc" | Add-Content $log
exit $rc
