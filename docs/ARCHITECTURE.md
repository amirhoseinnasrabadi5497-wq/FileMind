# FileMind Architecture

## Design Goals

FileMind separates presentation, background threading, filesystem engines, persistence, and platform integration into small, testable modules with zero cloud dependencies.

## Module Layout

```
FileMind/
├── app.py                     # Desktop entrypoint, high-DPI, AppUserModelID, QApplication bootstrap
├── FileMind.spec              # PyInstaller onedir build spec (x86_64, windowed, version info, icon)
├── file_version_info.txt      # Windows PE version resource metadata
├── filemind/
│   ├── constants.py           # Categories, color tokens, defaults, chunk sizes, navigation map
│   ├── config.py              # Runtime path resolution (portable ./data with LOCALAPPDATA fallback)
│   ├── logging_setup.py       # Rotating UTF-8 file logger (5 MB x 3 backups)
│   ├── models/
│   │   └── file_models.py     # Typed dataclasses shared across layers
│   ├── utils/
│   │   ├── formatting.py      # Byte sizes, timestamps, durations, size-input parsing
│   │   ├── safety.py          # Root containment, system path guard, symlink/junction checks, unique names
│   │   ├── platform_win.py    # DWM dark title bar, native open/reveal, psutil drives, SHFileOperationW Recycle Bin
│   │   └── icons.py           # Inline SVG renderer via QtSvg (cached 2x HiDPI pixmaps)
│   ├── database/
│   │   ├── db.py              # Thread-safe SQLite manager (WAL mode, FK constraints, RLock)
│   │   └── repository.py      # SettingsRepository, ActivityRepository, OrganizationRepository
│   ├── core/
│   │   ├── classifier.py      # Extension & special filename rules for all 8 categories
│   │   ├── hasher.py          # Streaming SHA-256 and 64 KiB head/tail partial hash
│   │   ├── scanner.py         # Iterative os.scandir DFS scanner + Explorer direct-child lister
│   │   ├── duplicates.py      # 3-stage pipeline: size grouping -> partial hash -> full SHA-256
│   │   ├── organizer.py       # Idempotent preview planner, safe move executor, batch undo
│   │   ├── large_files.py     # Ranked space consumers with threshold & top-N filtering
│   │   ├── search.py          # Case-insensitive substring/wildcard, ext, category, size & date query engine
│   │   └── insights.py        # Metadata, Windows attributes, safe 16 KB text preview & image metadata
│   ├── services/
│   │   └── app_service.py     # Service container owning DB, repositories, logger, session scan cache
│   ├── workers/
│   │   ├── base.py            # Cancellable QRunnable with Qt progress/finished/error signals
│   │   └── tasks.py           # Concrete workers for scan, duplicates, organize, undo, large files, search, hash
│   └── ui/
│       ├── main_window.py     # Shell, ambient glass backdrop, DWM integration, shortcuts, worker routing
│       ├── styles/theme.py    # 3 dark themes + dynamic QSS generator with bundled SVG indicators
│       ├── components/        # Sidebar, HeaderBar, StatCard, Donut/Bars/Disk charts, Dialogs, Delegates
│       └── pages/             # 9 functional pages (Dashboard, Explorer, Organizer, Duplicates, Large Files, Search, Insights, History, Settings)
├── assets/icons/              # Generated SVG, PNG, multi-size ICO, and QSS indicator SVGs
├── scripts/                   # setup.ps1, run.ps1, test.ps1, build.ps1, generate_icon.py, benchmark.py, capture_screenshots.py
└── tests/                     # unit/ and integration/ pytest suites
```

## Concurrency Model

- All expensive operations (directory scanning, duplicate detection, SHA-256 hashing, organization preview/execution/undo, large-file analysis, and background search) run on `QThreadPool` via `BaseWorker(QRunnable)`.
- Each worker holds a `threading.Event` cancel flag checked regularly in loops and chunk reads.
- `Progress` callbacks in `scanner.py` are throttled (every 150 files or 80 ms) so Qt's signal queue stays responsive on large trees.
- SQLite access is serialized with a `threading.RLock` and WAL mode so reads and writes never race.

## Data Flow

1. User explicitly chooses a root folder (`Ctrl+O` or button). No drive is scanned automatically.
2. `ScanWorker` produces a `ScanResult` (file metadata list, totals, category/extension aggregates, errors, skipped counts).
3. `AppService.record_scan()` persists an audit row and recent root in SQLite and caches `last_scan` in memory.
4. `DuplicateWorker`, `LargeFilesWorker`, and `SearchWorker` reuse the cached `FileEntry` list when fresh for the active root, eliminating redundant filesystem walks.
5. Any mutating action (`ORGANIZE`, `UNDO_ORGANIZE`, `RECYCLE_DUPLICATES`) invalidates the scan cache, logs full details to SQLite, and refreshes affected views.

## UI Styling Architecture

- `MainWindow.paintEvent()` paints a restrained two-point radial ambient gradient on deep navy `#070B12` so semi-transparent `GlassCard` surfaces deliver authentic layered depth with low CPU overhead.
- Native Windows 10/11 dark title bar styling uses `DwmSetWindowAttribute` (`20`/`19` fallback + `35` caption color on Win11).
- All icons are crisp vector SVGs rendered through `QtSvg` at 2x scale (`devicePixelRatio = 2.0`) with zero emoji characters.
