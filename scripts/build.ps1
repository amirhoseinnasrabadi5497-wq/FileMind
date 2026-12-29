$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tmpDir = 'D:\anitgraviti\file_anti\downloads_and_tools\tmp'
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$env:TEMP = $tmpDir
$env:TMP = $tmpDir

Set-Location $root
& "$root\.venv\Scripts\python.exe" "$root\scripts\generate_icon.py"

if (Test-Path "$root\build") { Remove-Item -Recurse -Force "$root\build" }
if (Test-Path "$root\dist\FileMind") { Remove-Item -Recurse -Force "$root\dist\FileMind" }

& "$root\.venv\Scripts\pyinstaller.exe" --noconfirm --clean "$root\FileMind.spec"
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

$zipPath = "$root\FileMind-Windows-Release.zip"
if (Test-Path $zipPath) { Remove-Item -Force $zipPath }
Compress-Archive -Path "$root\dist\FileMind" -DestinationPath $zipPath -CompressionLevel Optimal
Write-Host "Build complete:"
Write-Host "  EXE: $root\dist\FileMind\FileMind.exe"
Write-Host "  ZIP: $zipPath"
