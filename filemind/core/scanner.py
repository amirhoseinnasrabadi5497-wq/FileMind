"""Iterative, symlink-safe filesystem scanner powered by os.scandir."""

from __future__ import annotations

import os
import stat
import threading
import time
from collections.abc import Callable
from pathlib import Path

from filemind.constants import CATEGORIES
from filemind.core.classifier import classify_filename, normalize_extension
from filemind.models.file_models import FileEntry, ScanResult
from filemind.utils.platform_win import get_disk_stats_for_path
from filemind.utils.safety import (
    is_hidden_stat,
    is_reparse_or_symlink_stat,
    is_skip_system_dirname,
)


def _get_created_ts(st: os.stat_result) -> float:
    birthtime = getattr(st, "st_birthtime", None)
    if birthtime is not None:
        return float(birthtime)
    return float(st.st_ctime)


def scan_directory(
    root_path: Path | str,
    *,
    include_hidden: bool = True,
    follow_symlinks: bool = False,
    skip_system_dirs: bool = True,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> ScanResult:
    """Recursively scan root_path without crossing symlinks or NTFS junctions by default."""
    t0 = time.perf_counter()
    root = Path(root_path).resolve()
    result = ScanResult(
        root_path=str(root),
        category_counts={cat: 0 for cat in CATEGORIES},
        category_sizes={cat: 0 for cat in CATEGORIES},
        disk=get_disk_stats_for_path(root),
    )

    if not root.exists():
        result.errors.append(f"Directory does not exist: {root}")
        return result
    if not root.is_dir():
        result.errors.append(f"Path is not a directory: {root}")
        return result

    stack: list[Path] = [root]
    visited_dirs: set[tuple[int, int]] = set()
    if follow_symlinks:
        try:
            root_st = os.stat(root)
            visited_dirs.add((root_st.st_dev, root_st.st_ino))
        except OSError:
            pass

    last_report = 0.0
    while stack:
        if cancel_event and cancel_event.is_set():
            result.cancelled = True
            break

        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if cancel_event and cancel_event.is_set():
                        result.cancelled = True
                        break

                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError as exc:
                        result.errors.append(f"{entry.path}: {exc}")
                        continue

                    hidden = is_hidden_stat(entry.name, st)
                    if hidden and not include_hidden:
                        continue

                    is_link = is_reparse_or_symlink_stat(st)
                    is_dir = stat.S_ISDIR(st.st_mode)
                    if is_dir and not is_link:
                        is_junction = getattr(os.path, "isjunction", None)
                        if is_junction and is_junction(entry.path):
                            is_link = True

                    if is_dir:
                        if skip_system_dirs and is_skip_system_dirname(entry.name):
                            result.skipped_system_dirs += 1
                            continue
                        if is_link and not follow_symlinks:
                            result.skipped_symlinks += 1
                            continue
                        if follow_symlinks:
                            try:
                                target_st = os.stat(entry.path)
                                key = (target_st.st_dev, target_st.st_ino)
                                if key in visited_dirs:
                                    result.skipped_symlinks += 1
                                    continue
                                visited_dirs.add(key)
                            except OSError as exc:
                                result.errors.append(f"{entry.path}: {exc}")
                                continue
                        result.total_folders += 1
                        stack.append(Path(entry.path))
                        continue

                    if not stat.S_ISREG(st.st_mode) and not is_link:
                        continue
                    if is_link and not follow_symlinks:
                        result.skipped_symlinks += 1
                        continue

                    ext = normalize_extension(entry.name)
                    cat = classify_filename(entry.name)
                    size = int(st.st_size)

                    file_entry = FileEntry(
                        path=entry.path,
                        name=entry.name,
                        extension=ext,
                        category=cat,
                        size=size,
                        modified_ts=float(st.st_mtime),
                        created_ts=_get_created_ts(st),
                        is_dir=False,
                        is_symlink=is_link,
                        is_hidden=hidden,
                    )
                    result.files.append(file_entry)
                    result.total_files += 1
                    result.total_size += size
                    result.category_counts[cat] = result.category_counts.get(cat, 0) + 1
                    result.category_sizes[cat] = result.category_sizes.get(cat, 0) + size
                    ext_key = ext if ext else "(no ext)"
                    result.extension_sizes[ext_key] = result.extension_sizes.get(ext_key, 0) + size

                    if progress_cb is not None:
                        now = time.perf_counter()
                        if result.total_files % 150 == 0 or (now - last_report) >= 0.08:
                            last_report = now
                            progress_cb(result.total_files, 0, f"Scanning: {current.name}")

        except PermissionError as exc:
            result.errors.append(f"Permission denied: {current} ({exc})")
        except OSError as exc:
            result.errors.append(f"Cannot read directory: {current} ({exc})")

    if progress_cb is not None and not result.cancelled:
        progress_cb(result.total_files, result.total_files, "Scan complete")

    result.duration_seconds = time.perf_counter() - t0
    return result


def list_directory_children(
    directory: Path | str,
    *,
    include_hidden: bool = True,
) -> tuple[list[FileEntry], list[str]]:
    """List direct children (folders + files) of one directory for the File Explorer."""
    target = Path(directory)
    entries: list[FileEntry] = []
    errors: list[str] = []

    try:
        with os.scandir(target) as it:
            for entry in it:
                try:
                    st = entry.stat(follow_symlinks=False)
                except OSError as exc:
                    errors.append(f"{entry.name}: {exc}")
                    continue

                hidden = is_hidden_stat(entry.name, st)
                if hidden and not include_hidden:
                    continue

                is_link = is_reparse_or_symlink_stat(st)
                is_dir = stat.S_ISDIR(st.st_mode)
                ext = "" if is_dir else normalize_extension(entry.name)
                cat = "Folder" if is_dir else classify_filename(entry.name)
                size = 0 if is_dir else int(st.st_size)

                entries.append(
                    FileEntry(
                        path=entry.path,
                        name=entry.name,
                        extension=ext,
                        category=cat,
                        size=size,
                        modified_ts=float(st.st_mtime),
                        created_ts=_get_created_ts(st),
                        is_dir=is_dir,
                        is_symlink=is_link,
                        is_hidden=hidden,
                    )
                )
    except PermissionError as exc:
        errors.append(f"Permission denied: {target} ({exc})")
    except OSError as exc:
        errors.append(f"Cannot read folder: {target} ({exc})")

    entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
    return entries, errors
