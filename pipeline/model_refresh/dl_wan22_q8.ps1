# Downloads one Wan 2.2 I2V A14B Q8_0 GGUF expert (QuantStack, Apache-2.0) with resume,
# then checks its SHA-256 against the Hugging Face LFS oid. Owner decision "Keep Q8" (JAY-2, 8 Dec 2026).
# Usage: powershell -File dl_wan22_q8.ps1 -Expert HighNoise|LowNoise
param([Parameter(Mandatory)][ValidateSet('HighNoise','LowNoise')][string]$Expert)
$ErrorActionPreference = 'Stop'
$sha = @{ HighNoise = '619a66032c28e1b27882dfccc0bf93e51edb1491e8d4e4c6f291726abe4de8aa'
          LowNoise  = '029c7adc74de4f7804905c5e4fb9335d0862cd2fc37191df526aeac13b64425e' }
$size = 15406608896
$name = "Wan2.2-I2V-A14B-$Expert-Q8_0.gguf"
$dir  = 'C:\work\studio_media_r2\models\diffusion_models'
$out  = Join-Path $dir $name
$log  = "D:\studio_media\logs\dl_wan22_q8_$Expert.log"
$url  = "https://huggingface.co/QuantStack/Wan2.2-I2V-A14B-GGUF/resolve/main/$Expert/$name"
"$(Get-Date -Format s) start $url" | Add-Content $log
for ($i = 1; $i -le 20; $i++) {
    & curl.exe -L --fail -C - --retry 5 --retry-delay 10 -sS -o $out $url 2>&1 | Add-Content $log
    if ((Test-Path $out) -and (Get-Item $out).Length -eq $size) { break }
    "$(Get-Date -Format s) attempt $i incomplete, retrying" | Add-Content $log
    Start-Sleep 15
}
if ((Get-Item $out).Length -ne $size) { "$(Get-Date -Format s) FAILED size" | Add-Content $log; exit 1 }
$h = (Get-FileHash $out -Algorithm SHA256).Hash.ToLower()
if ($h -eq $sha[$Expert]) {
    "$(Get-Date -Format s) OK sha256 $h" | Add-Content $log
    Set-Content "$out.verified" $h -Encoding ascii
} else {
    "$(Get-Date -Format s) SHA MISMATCH $h" | Add-Content $log; exit 2
}
