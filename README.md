# FileMind

FileMind is a local Windows desktop application for inspecting, organizing, searching, and deduplicating files without cloud services, accounts, or paid dependencies.

## Requirements

- Windows 10 or Windows 11 (64-bit)
- Python 3.12+ (developed and verified with Python 3.14.3 and PySide6 6.12.1)

## Quick Start (PowerShell)

```powershell
Set-Location D:\anitgraviti\file_anti\projects\FileMind
.\scripts\setup.ps1
.\scripts\run.ps1
```

## Tests and Build

```powershell
.\scripts\test.ps1
.\scripts\build.ps1
```

## Features

- **Dashboard**: live scan metrics, drive capacity via `psutil`, interactive file-type distribution chart, recent roots, and SQLite-backed activity feed.
- **File Explorer**: root-scoped folder navigation, breadcrumb bar, numeric/date sorting, filtering, search, open file, reveal in Explorer, and context menus.
- **Smart Organizer**: rule-based categorization into 8 categories (`Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Code`, `Installers`, `Others`) with preview, intra-batch and disk collision renaming, explicit confirmation, error reporting, and batch undo.
- **Duplicate Finder**: exact-size grouping, partial-hash pre-filtering, and full streaming SHA-256 verification with reclaimable storage totals, smart selection helpers, and reversible Recycle Bin removal.
- **Large Files Analyzer**: top-N largest files, size threshold filters, proportional size bars, reveal in Explorer, and CSV export.
- **Intelligent Search**: background-threaded filename, wildcard, extension, category, min/max size, and modified-date filtering.
- **File Insights**: metadata, timestamps, Windows file attributes, safe local preview, and on-demand streaming SHA-256 calculation/verification.
- **Activity History**: persistent SQLite log of scans, moves, undos, duplicate checks, exports, and errors with filtering and CSV export.
- **Settings**: persistent dark themes, scan preferences, confirmation policies, database/log paths, and app diagnostics.

## Offline and Safety Guarantee

All scanning, hashing, previews, history, and preferences run locally. FileMind never follows directory symlinks or NTFS junctions by default, never overwrites existing files, never auto-scans `C:\`, and never performs automatic permanent deletions.

## Documentation

- [ENVIRONMENT_AUDIT.md](ENVIRONMENT_AUDIT.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/SECURITY.md](docs/SECURITY.md)
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- [TEST_REPORT.md](TEST_REPORT.md)
- [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md)
- [BUILD_REPORT.md](BUILD_REPORT.md)
- [CHANGELOG.md](CHANGELOG.md)
