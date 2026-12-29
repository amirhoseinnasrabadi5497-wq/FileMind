# Build Report

## Build Configuration

| Property | Value |
| --- | --- |
| Packager | PyInstaller `6.22.3` (`FileMind.spec`, `onedir`, `windowed`, `x86_64`) |
| Python Runtime | Python `3.14.3` (64-bit) from `.venv` |
| Qt / PySide6 | `PySide6-Essentials 6.12.1` (`Qt 6.12.1`, `QtSvg` bundled) |
| Target Platform | Windows 10 / Windows 11 (64-bit) |
| Console Window | Disabled (`console=False`) |
| UPX Compression | Disabled (clean Defender/SmartScreen compatibility) |
| Bytecode Optimization | `optimize=1` |
| Code Signing | Unsigned (zero-budget constraint; no paid EV/OV certificate) |

## Output Artifacts

| Artifact | Path | Size | SHA-256 |
| --- | --- | ---: | --- |
| Executable | `D:\anitgraviti\file_anti\projects\FileMind\dist\FileMind\FileMind.exe` | 2.38 MB (2,498,214 bytes) | `2B2282C87BD93285DAC2F936E002F0BC233E6417B7F70846966229F5F434866D` |
| Distribution Folder | `D:\anitgraviti\file_anti\projects\FileMind\dist\FileMind\` | 96.71 MB (210 files) | — |
| Release Archive | `D:\anitgraviti\file_anti\projects\FileMind\FileMind-Windows-Release.zip` | 38.53 MB (40,406,848 bytes) | `5500544FD0A94657FBE4716C5FF766E63F70F28EF8476B370897E6AA6D8047FE` |

## Embedded Windows PE Version Metadata

- **ProductName**: `FileMind`
- **ProductVersion**: `1.0.0.0`
- **FileVersion**: `1.0.0.0`
- **FileDescription**: `FileMind - Local File Intelligence & Organization`
- **OriginalFilename**: `FileMind.exe`
- **Icon**: `assets/icons/filemind.ico` (16, 24, 32, 48, 64, 128, 256 px)

## Bundled Runtime & Asset Checks

- `_internal\assets\icons\filemind.ico`: Present (`True`)
- `_internal\assets\icons\ui_check.svg`: Present (`True`)
- `_internal\PySide6\Qt6Svg.dll`: Present (`True`)
- `_internal\PySide6\plugins\imageformats\`: `qgif.dll`, `qicns.dll`, `qico.dll`, `qjpeg.dll`, `qsvg.dll`, `qtga.dll`, `qtiff.dll`, `qwbmp.dll`, `qwebp.dll`

## Live Startup Verification

Launched `dist\FileMind\FileMind.exe` directly on Windows 11 Build 26100:

- Process stayed alive for 4 seconds: `PID=3684`
- Window title reported: `FileMind — Local File Intelligence`
- Responding: `True`
- Working set memory: `109.1 MB`
- Portable SQLite database created: `dist\FileMind\data\filemind.sqlite3` (`True`)
- Rotating log file created: `dist\FileMind\data\logs\filemind.log` (`True`)
- Log entry recorded: `FileMind started | data_dir=...\dist\FileMind\data | db=...\dist\FileMind\data\filemind.sqlite3`
- Graceful close via `CloseMainWindow()`: `ExitCode=0`
- Temporary runtime `dist\FileMind\data\` directory was removed after verification so the folder ships spotless.

## Notes

- During PyInstaller build, PyInstaller wrote its internal hook/config cache under its default `%LOCALAPPDATA%\pyinstaller` folder; project `build/`, `dist/`, `.venv/`, `TEMP`/`TMP`, and `PIP_CACHE_DIR` all remained on `D:\`.
- Because `FileMind.exe` is unsigned, Windows SmartScreen may show an "Unknown Publisher" prompt when first run on another PC.
