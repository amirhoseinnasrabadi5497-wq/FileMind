# Test Report

Executed on Windows 11 Build 26100 (64-bit) using Python 3.14.3 and pytest 9.2.0 inside `D:\anitgraviti\file_anti\projects\FileMind\.venv`.

## Latest Run Summary

| Metric | Value |
| --- | ---: |
| Total Tests | 29 |
| Passed | 29 |
| Failed | 0 |
| Skipped | 0 |
| Duration | 1.12 s |
| Test Command | `QT_QPA_PLATFORM=offscreen .venv\Scripts\python.exe -m pytest tests/ --basetemp=D:\anitgraviti\file_anti\downloads_and_tools\tmp\fm_pytest` |

## Test Coverage Breakdown

| Test File | Tests | Scope |
| --- | ---: | --- |
| `tests/unit/test_classifier.py` | 2 | All 8 categories, case-insensitivity, `.tar.gz`, dotfiles, `Dockerfile`/`Makefile`/`README` |
| `tests/unit/test_formatting.py` | 2 | Byte formatting, exact bytes, size parsing, duration formatting |
| `tests/unit/test_safety.py` | 4 | Root containment, protected Windows paths, collision-safe renaming, overwrite/escape blocks |
| `tests/unit/test_hasher.py` | 3 | Streaming SHA-256 accuracy vs stdlib, progress callback & cancellation, partial hash tail check |
| `tests/unit/test_scanner.py` | 5 | Metrics, hidden file filtering, missing & mocked `PermissionError`, NTFS junction skip, cancel & child listing |
| `tests/unit/test_duplicates.py` | 3 | Exact match vs same-size different bytes, >256 KiB partial-hash middle-mutation test, 0-byte toggle |
| `tests/unit/test_organizer.py` | 2 | Preview, disk + intra-batch collision rename, execute without overwrite, undo restore, system-path block |
| `tests/unit/test_large_files_and_search.py` | 2 | Top-N ranking, min-size filter, extension parser, substring, wildcard, category & size search |
| `tests/unit/test_insights.py` | 2 | Text metadata/preview, deferred SHA-256, binary preview skip, missing file error |
| `tests/unit/test_database.py` | 2 | Settings persistence across DB close/reopen, activity logs, filters, recent roots, org batch undo state |
| `tests/integration/test_workers.py` | 1 | Real `QThreadPool` execution of `ScanWorker`, `DuplicateWorker`, `OrganizePreviewWorker`, `SearchWorker`, `HashWorker` |
| `tests/integration/test_ui_smoke.py` | 1 | `MainWindow` mounts all 9 pages, live theme switching across 3 themes, binds real engine outputs across all views |

## Defects Discovered & Fixed During Testing

1. **Windows hidden dotfile detection bug (`filemind/utils/safety.py`)**:
   - Failure: `test_scan_excludes_hidden_when_disabled` failed because normal Windows dotfiles carry `FILE_ATTRIBUTE_ARCHIVE` (`0x20`), making `bool(attrs)` True and bypassing `name.startswith(".")`.
   - Fix: Updated `is_hidden_stat()` to return `True` if `FILE_ATTRIBUTE_HIDDEN` is set OR `name.startswith(".")`.
2. **NTFS junction check hardening (`filemind/core/scanner.py`)**:
   - Failure: `test_scan_skips_reparse_point_directories` exposed that `entry.stat(follow_symlinks=False).st_ino` can differ/be `0` from `os.lstat()` on Windows `os.scandir` entries.
   - Fix: Added explicit `os.path.isjunction(entry.path)` check alongside `is_reparse_or_symlink_stat(st)` in `scanner.py`, and updated the test mock to intercept `os.path.isjunction`.
3. **Test fixture count correction (`tests/unit/test_scanner.py`)**:
   - Failure: `test_scan_directory_metrics` expected `4` Documents instead of `5` (missed `empty.txt` in `conftest.py`).
   - Fix: Updated expected count to `5` with explicit comment.

## Real GUI Visual Verification

All 10 views (`00_dashboard_empty.png` through `09_settings.png`) were rendered on the native Windows Qt platform at `1340x840` via `scripts/capture_screenshots.py` and visually inspected. Issues fixed after first inspection:

1. Empty-state card description clipping on Dashboard (`EmptyStateWidget` height & word wrap).
2. Missing white checkmarks on checked `QCheckBox`/`QTableWidget`/`QTreeWidget` indicators and square combo arrows — resolved with crisp bundled SVGs (`ui_check.svg`, `ui_chevron_down.svg`, `ui_chevron_up.svg`).
3. Clipped Smart Organizer header subtitle — enabled `wordWrap` and tightened copy.
4. Truncated Duplicate Finder group headers — switched to full-width spanned group rows.
5. Aggressive `"D:..."` truncation in path columns — disabled table word-wrap, switched to `ElideMiddle`, added full-path tooltips, and normalized row heights (`34–36px`).
6. Size bar slightly overlapping text in Large Files Analyzer — adjusted delegate text rect vertically above the 3px bar.
7. Header pill height alignment, File Insights path scroll reset (`setCursorPosition(0)`), distinct category colors, and `<0.1%` precision in Dashboard legend.

## Known Test Limitations

- Recycle Bin integration (`SHFileOperationW`) was not invoked automatically during pytest to avoid mutating the host Recycle Bin; the confirmation flow and error handling paths were reviewed statically.
- Permission errors and NTFS junction traversal were verified using targeted mocks because automated runs do not require elevated privileges or modified NTFS ACLs.
