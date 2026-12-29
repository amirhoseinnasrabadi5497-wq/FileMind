# FileMind User Guide

## Getting Started

1. Launch `FileMind.exe` (or run `.\scripts\run.ps1` from source).
2. Click **Select Folder** (or press `Ctrl+O`). FileMind never scans `C:\` automatically.
3. Wait for the background scan to finish. You can cancel long scans anytime with **Cancel** or `Escape`.

## Navigation & Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+O` | Select root folder |
| `Ctrl+K` | Focus top quick-search input |
| `Ctrl+R` / `F5` | Rescan active folder |
| `Ctrl+1` – `Ctrl+9` | Switch between workspace pages |
| `Escape` | Cancel active background task |

## Using Each View

- **Dashboard**: View total files, folders, scanned bytes, drive usage (switch drives via the dropdown), interactive file-type ring chart (click a slice to filter Search), top extensions, recent roots, and recent activity.
- **Explorer**: Double-click folders to navigate inside the selected root (cannot navigate above root). Use **Up**, inline filter, category dropdown, column sorting (true numeric/date ordering), and right-click context menu for **Open File**, **Open Containing Folder**, **Inspect in File Insights**, and **Copy Full Path**.
- **Smart Organizer**: Choose optional subfolder/dotfile inclusion, click **Generate Preview**, uncheck any items you want to skip, review collision-safe renames, then click **Organize Selected** and confirm. Use **Undo Last Batch** to safely restore moved files.
- **Duplicate Finder**: Click **Find Duplicates** to run size grouping, 64 KiB head/tail partial checks, and full streaming SHA-256 verification. Use **Select Redundant (Keep Oldest/Newest)** for quick review, then **Move Selected to Recycle Bin** with explicit confirmation.
- **Large Files Analyzer**: Filter by minimum size and Top-N count, inspect proportional bar indicators, reveal files in Explorer, or export a UTF-8 CSV report.
- **Intelligent Search**: Combine substring or wildcard (`*`, `?`) matching, comma-separated extensions, category, min/max size, and modified date bounds.
- **File Insights**: Inspect any file from context menus, **Pick File...**, or drag-and-drop. View timestamps, Windows attributes, local text/image preview, and click **Compute SHA-256** (with optional expected hash match verification).
- **History**: Filter audit records by action, status, or text; click any row to inspect structured JSON details; export CSV or clear logs with confirmation.
- **Settings**: Switch live between **Midnight Glass**, **Obsidian Slate**, and **Deep Carbon** themes, toggle reduced animations, adjust scan defaults, copy/open SQLite DB and log locations, and reset defaults.
