# JAY-9 11 Dec (owner: "speed up"): 3 parallel score_images workers; rows already in the out file are skipped.
param([string]$Root,[string]$Glob,[string]$Out,[string]$Prefix,[int]$N=3)
Set-Location 'D:\youtube_channel\pipeline\model_refresh'
$L = 'D:\studio_media\logs\lora\score_par.log'
$ps = 0..($N-1) | ForEach-Object { Start-Process -PassThru -WindowStyle Hidden -FilePath python.exe -ArgumentList '-I','score_images.py','--root',$Root,'--glob',$Glob,'--out',$Out,'--prefix',$Prefix,'--shard',"$_/$N" -RedirectStandardOutput "D:\studio_media\logs\lora\score_par_$_.out" -RedirectStandardError "D:\studio_media\logs\lora\score_par_$_.err" }
$ps | Wait-Process
"$(Get-Date -Format s) done $Prefix $Out" | Out-File -Append -Encoding utf8 $L