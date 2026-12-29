"""Large files analyzer."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from filemind.core.scanner import scan_directory
from filemind.models.file_models import FileEntry


def analyze_large_files(
    root_path: Path | str,
    *,
    files: list[FileEntry] | None = None,
    min_size_bytes: int = 0,
    limit: int | None = 100,
    include_hidden: bool = True,
    follow_symlinks: bool = False,
    skip_system_dirs: bool = True,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> tuple[list[FileEntry], int, list[str]]:
    """Return (largest_files, total_root_bytes, errors) sorted descending by size."""
    errors: list[str] = []
    if files is None:
        scan = scan_directory(
            root_path,
            include_hidden=include_hidden,
            follow_symlinks=follow_symlinks,
            skip_system_dirs=skip_system_dirs,
            cancel_event=cancel_event,
            progress_cb=progress_cb,
        )
        errors.extend(scan.errors)
        if scan.cancelled:
            return [], 0, errors
        source = scan.files
        total_bytes = scan.total_size
    else:
        source = files
        total_bytes = sum(f.size for f in source if not f.is_dir)

    filtered = [f for f in source if not f.is_dir and f.size >= min_size_bytes]
    filtered.sort(key=lambda f: f.size, reverse=True)
    if limit is not None and limit > 0:
        filtered = filtered[:limit]
    return filtered, total_bytes, errors
