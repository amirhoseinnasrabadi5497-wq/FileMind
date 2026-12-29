$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tmpDir = 'D:\anitgraviti\file_anti\downloads_and_tools\tmp'
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$env:TEMP = $tmpDir
$env:TMP = $tmpDir
$env:QT_QPA_PLATFORM = 'offscreen'
Set-Location $root
& "$root\.venv\Scripts\python.exe" -m pytest tests/
