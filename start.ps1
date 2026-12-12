param([string]$PhoneUrl = '')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:BOUFFE_PHONE_URL = $PhoneUrl
if (Get-NetTCPConnection -LocalPort 8077 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 8077 is already in use.' }
New-Item -ItemType Directory -Force -Path "$PSScriptRoot\data" | Out-Null
$process = Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\python.exe" -ArgumentList 'app.py' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput "$PSScriptRoot\data\app.log" -RedirectStandardError "$PSScriptRoot\data\server.log"
$process.Id | Set-Content -LiteralPath "$PSScriptRoot\data\server.pid"
Write-Output "Bouffe started on http://127.0.0.1:8077 ($($process.Id))"
