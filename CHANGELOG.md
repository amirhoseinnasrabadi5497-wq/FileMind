# Changelog

## 1.0.0 (2026-12-29)

- Initial complete Windows desktop release of FileMind.
- Implemented all 9 functional views: Dashboard, File Explorer, Smart Organizer, Duplicate Finder, Large Files Analyzer, Intelligent Search, File Insights, Activity History, and Settings.
- Built iterative symlink/junction-safe `os.scandir` scanner, rule-based 8-category classifier, 3-stage streaming SHA-256 duplicate finder, collision-safe Smart Organizer with batch undo, background query engine, and SQLite persistence.
- Added Premium Dark / Glassmorphism PySide6 theme suite (`Midnight Glass`, `Obsidian Slate`, `Deep Carbon`), custom SVG vector icons, Windows 10/11 DWM dark title bar, and keyboard shortcuts.
- Added Windows safety guards: zero automatic permanent deletion, explicit confirmation dialogs, Recycle Bin integration (`SHFileOperationW`), root containment, protected system path blocks, and intra-batch collision prevention.
- Added 29 automated unit and integration tests, performance benchmarks, and PyInstaller onedir Windows packaging (`FileMind.exe` + `FileMind-Windows-Release.zip`).
