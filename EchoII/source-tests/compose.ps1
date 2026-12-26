$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$ae='D:\Program Files (x86)\AE\Adobe After Effects 2025\Support Files'
$frames=python -c "import av;c=av.open('Clean.mov');s=c.streams.video[0];assert s.frames==8976 and s.average_rate==30;print(s.frames)"
if($LASTEXITCODE -ne 0 -or $frames -ne 8976){ throw 'Incomplete negative' }
Set-Content -LiteralPath edit-ready.txt -Value "Render"
Start-Process -FilePath "$ae\AfterFX.exe" -ArgumentList "-r `"$PSScriptRoot\titles.jsx`"" -WindowStyle Hidden
