$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

$localPython312 = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
if (Test-Path $localPython312) {
    & $localPython312 tools/last30days-ui.py
    exit $LASTEXITCODE
}

py -3.12 tools/last30days-ui.py
