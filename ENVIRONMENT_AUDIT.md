# Environment Audit

Recorded before project scaffolding and dependency installation.

## Host System

| Property | Value |
| --- | --- |
| Operating System | Microsoft Windows 11 Enterprise |
| Version / Build | `10.0.26100` (Build `26100`, 64-bit) |
| CPU | 13th Gen Intel(R) Core(TM) i5-13400F (10 cores / 16 logical processors, 2500 MHz base) |
| Architecture | x86_64 (64-bit, `Win32_Processor.Architecture = 9`) |
| RAM | 15.84 GB total (7.1 GB free at audit time) |
| GPU (Primary) | NVIDIA GeForce RTX 3050 (Driver `32.0.16.2147`, 4 GB VRAM reported) |
| GPU (Virtual) | MuMuPlayer Virtual Display Adapter (Driver `22.3.52.447`) |

## Disk Space

| Drive | Used (GB) | Free (GB) | Root |
| --- | ---: | ---: | --- |
| C: | 103.78 | 47.22 | `C:\` |
| D: | 683.09 | 96.50 | `D:\` |

All project files, virtual environment, pip cache, temp directories, build artifacts, and local runtime data are kept under `D:\anitgraviti\file_anti\`.

## Python and Package Tooling

| Tool | Version / Path |
| --- | --- |
| System Python | Python `3.14.3` (64-bit) at `C:\Users\PSG\AppData\Local\Programs\Python\Python314\python.exe` |
| `py` launcher | `3.14.3150.1013` (`C:\Windows\py.exe`), only Python 3.14 registered |
| `pip` | `25.3` |
| `uv` | `0.13.6` (`D:\anitgraviti\file_anti\downloads_and_tools\uv-bin`) |
| Pre-installed global packages | `pillow 13.0.0`, `psutil 7.2.2` (no PySide6/PyQt/PyInstaller/pytest globally) |
| Local Windows fonts | `Segoe UI` (`segoeui.ttf`, variants) and `SegoeIcons.ttf` available in `C:\Windows\Fonts` |

## Available Development Tools

- Git `2.56.0.windows.1` (`D:\git\Git\cmd\git.exe`)
- Node.js (`C:\Program Files\nodejs\node.exe`)
- .NET CLI (`C:\Program Files\dotnet\dotnet.exe`)
- VS Code (`C:\Users\PSG\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd`)
- FFmpeg (`Gyan.FFmpeg` on PATH)

## Workspace Audit

- Target directory `D:\anitgraviti\file_anti\projects\FileMind` did not exist prior to project creation.
- Existing unrelated projects in `D:\anitgraviti\file_anti\projects\` were left untouched.

## Wheel Compatibility Check

Verified against PyPI index from Python 3.14.3 (64-bit):

- `PySide6` latest: `6.12.1` (using `PySide6-Essentials==6.12.1` to exclude unnecessary heavy addons)
- `pyinstaller` latest: `6.22.3`
- `pytest` latest: `9.2.0`
- `psutil` latest: `7.2.2`

## Project Virtual Environment

- Path: `D:\anitgraviti\file_anti\projects\FileMind\.venv`
- Isolation: Global Python on `C:` is not modified.
- Pip cache: `D:\anitgraviti\file_anti\downloads_and_tools\pip-cache`
- Temp dir during install/build: `D:\anitgraviti\file_anti\downloads_and_tools\tmp`
- Exact installed versions (verified in `.venv`):
  - `PySide6-Essentials 6.12.1` (`Qt 6.12.1`, `QtSvg` verified OK)
  - `shiboken6 6.12.1`
  - `psutil 7.2.2`
  - `pytest 9.2.0`
  - `pyinstaller 6.22.3`
  - `pillow 13.0.0`
