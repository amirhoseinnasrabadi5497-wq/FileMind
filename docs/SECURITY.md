# FileMind Security and Data Safety

FileMind operates directly on local user files. Every destructive or mutating workflow is guarded by explicit technical invariants.

## Threat Model & Protections

| Risk | Mitigation |
| --- | --- |
| Accidental permanent deletion | FileMind contains no `os.unlink`, `os.remove`, or `shutil.rmtree` calls in production application code. Duplicate removal uses Windows `SHFileOperationW` with `FOF_ALLOWUNDO` (Recycle Bin only) and never falls back to permanent delete. |
| Silent file movement | Smart Organizer always generates a read-only preview first and requires confirmation in `ConfirmActionDialog` summarizing file counts, categories, and collision renames. |
| Accidental file overwrites | `make_unique_path()` checks both existing disk files and an in-memory case-folded intra-batch reservation set, renaming collisions to `name (1).ext`, `name (2).ext`, etc. `validate_safe_move()` rejects any move where `destination.exists()`. |
| Path traversal / root escape | `is_within_root()` normalizes paths case-insensitively on Windows and validates `Path.is_relative_to()` before Explorer navigation, organization moves, and undo restores. |
| Symlink & NTFS junction loops | Recursive scanning uses `follow_symlinks=False` by default, checks `stat.S_ISLNK`, `FILE_ATTRIBUTE_REPARSE_POINT`, and Python `os.path.isjunction()`. Even if the user explicitly overrides this in Settings (after a warning dialog), visited `(st_dev, st_ino)` pairs prevent infinite cycles. |
| System folder damage | `is_protected_system_path()` blocks drive roots (`C:\`, `D:\`, etc.), `Windows`, `System32`, `Program Files`, `Program Files (x86)`, `ProgramData`, `$Recycle.Bin`, `System Volume Information`, `Recovery`, `Boot`, and `EFI` from bulk organization moves. |
| Unreadable / locked files | `PermissionError` and `OSError` are caught per directory/file, recorded in result error arrays and SQLite `activity_logs`, and never crash the worker or UI. |
| Memory exhaustion on large files | `compute_sha256()` streams files in 1 MiB chunks (`HASH_CHUNK_SIZE`). Text preview reads at most 16 KiB and rejects files containing NUL bytes in the first 1 KiB. Image previews are capped at 20 MiB. |
| SQL injection | All SQLite queries in `repository.py` use parameterized `?` placeholders. No dynamic user input is interpolated into SQL statements. |
| Network / telemetry exfiltration | FileMind performs zero network requests, contains zero HTTP clients, requires no account, and uses zero cloud APIs. |
| Automatic full-drive scan | FileMind starts with no active folder and never auto-scans `C:\`. |

## Auditability

Every scan, organization batch (plus per-file source/destination records in `organization_items`), batch undo, Recycle Bin removal, CSV export, settings save, and unhandled worker error is logged to SQLite (`activity_logs`) and a rotating local log file (`filemind.log`, 5 MB x 3 backups).

## Known Security Limitations

- FileMind does not sandbox OS-opened files; double-clicking or clicking **Open File** hands the file to Windows' default handler (`os.startfile`), which carries standard OS execution risks for untrusted executables or scripts.
- Windows code signing (EV/OV Authenticode certificate) requires a paid certificate outside the zero-budget constraint, so Windows SmartScreen may warn on unsigned local builds.
- Settings and Activity History are stored in plaintext local SQLite under the user's writable data directory (standard for local desktop utilities containing no credentials or secrets).
