# Renders scripts/og.html to og-image.png (1200x630) with headless Edge.
$root = Split-Path $PSScriptRoot -Parent
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { throw "Microsoft Edge not found" }
$src = "file:///" + ((Join-Path $PSScriptRoot "og.html") -replace '\\', '/')
$out = Join-Path $root "og-image.png"
& $edge --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1200,630 --virtual-time-budget=4000 "--screenshot=$out" $src | Out-Null
Start-Sleep -Seconds 2
Write-Output "wrote $out"
