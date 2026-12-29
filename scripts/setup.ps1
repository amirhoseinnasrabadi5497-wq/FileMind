$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pipCache = 'D:\anitgraviti\file_anti\downloads_and_tools\pip-cache'
$tmpDir = 'D:\anitgraviti\file_anti\downloads_and_tools\tmp'

New-Item -ItemType Directory -Force -Path $pipCache, $tmpDir | Out-Null
$env:PIP_CACHE_DIR = $pipCache
$env:TEMP = $tmpDir
$env:TMP = $tmpDir

if (-not (Test-Path "$root\.venv\Scripts\python.exe")) {
    python -m venv "$root\.venv"
}
& "$root\.venv\Scripts\python.exe" -m pip install -r "$root\requirements-dev.txt"
& "$root\.venv\Scripts\python.exe" "$root\scripts\generate_icon.py"
Write-Host "FileMind setup complete."
