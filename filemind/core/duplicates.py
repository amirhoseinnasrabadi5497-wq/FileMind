"""Duplicate file detector using size grouping, partial hashing, and full streaming SHA-256."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

from filemind.constants import PARTIAL_HASH_THRESHOLD
from filemind.core.hasher import HashCancelledError, compute_partial_hash, compute_sha256
from filemind.core.scanner import scan_directory
from filemind.models.file_models import DuplicateGroup, DuplicateScanResult, FileEntry


def find_duplicates(
    root_path: Path | str,
    *,
    files: list[FileEntry] | None = None,
    min_size_bytes: int = 1,
    include_hidden: bool = True,
    follow_symlinks: bool = False,
    skip_system_dirs: bool = True,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> DuplicateScanResult:
    """Detect exact byte-for-byte duplicate files using streaming SHA-256 hashing."""
    t0 = time.perf_counter()
    root = Path(root_path).resolve()
    result = DuplicateScanResult(root_path=str(root))

    if files is None:
        if progress_cb:
            progress_cb(0, 0, "Collecting files...")
        scan = scan_directory(
            root,
            include_hidden=include_hidden,
            follow_symlinks=follow_symlinks,
            skip_system_dirs=skip_system_dirs,
            cancel_event=cancel_event,
            progress_cb=progress_cb,
        )
        result.errors.extend(scan.errors)
        result.skipped_symlinks = scan.skipped_symlinks
        if scan.cancelled:
            result.cancelled = True
            result.duration_seconds = time.perf_counter() - t0
            return result
        source_files = scan.files
    else:
        source_files = files

    result.total_files_scanned = len(source_files)

    # Stage 1: Group by exact byte size
    by_size: dict[int, list[FileEntry]] = defaultdict(list)
    for fe in source_files:
        if fe.is_dir or fe.size < min_size_bytes:
            continue
        by_size[fe.size].append(fe)

    size_groups = [grp for grp in by_size.values() if len(grp) >= 2]
    size_candidates = sum(len(grp) for grp in size_groups)
    result.size_candidates = size_candidates

    if size_candidates == 0:
        result.duration_seconds = time.perf_counter() - t0
        if progress_cb:
            progress_cb(1, 1, "No size matches found")
        return result

    # Stage 2: Partial hash pre-filter for larger files (> 256 KiB)
    partial_groups: list[tuple[int, list[FileEntry]]] = []
    processed = 0
    for grp in size_groups:
        if cancel_event and cancel_event.is_set():
            result.cancelled = True
            break
        file_size = grp[0].size
        if file_size > PARTIAL_HASH_THRESHOLD:
            buckets: dict[str, list[FileEntry]] = defaultdict(list)
            for fe in grp:
                if cancel_event and cancel_event.is_set():
                    result.cancelled = True
                    break
                processed += 1
                if progress_cb and (processed % 10 == 0 or processed == size_candidates):
                    progress_cb(processed, size_candidates, f"Quick check: {fe.name}")
                try:
                    p_hash = compute_partial_hash(fe.path, fe.size, cancel_event=cancel_event)
                    buckets[p_hash].append(fe)
                except HashCancelledError:
                    result.cancelled = True
                    break
                except OSError as exc:
                    result.errors.append(f"{fe.path}: {exc}")
            for sub in buckets.values():
                if len(sub) >= 2:
                    partial_groups.append((file_size, sub))
        else:
            partial_groups.append((file_size, grp))

    if result.cancelled:
        result.duration_seconds = time.perf_counter() - t0
        return result

    # Stage 3: Full streaming SHA-256 verification
    to_hash_total = sum(len(sub) for _, sub in partial_groups)
    hashed_count = 0
    for file_size, grp in partial_groups:
        if cancel_event and cancel_event.is_set():
            result.cancelled = True
            break
        by_sha: dict[str, list[FileEntry]] = defaultdict(list)
        for fe in grp:
            if cancel_event and cancel_event.is_set():
                result.cancelled = True
                break
            hashed_count += 1
            if progress_cb:
                progress_cb(hashed_count, to_hash_total, f"Hashing: {fe.name}")
            try:
                digest = compute_sha256(fe.path, cancel_event=cancel_event)
                by_sha[digest].append(fe)
            except HashCancelledError:
                result.cancelled = True
                break
            except OSError as exc:
                result.errors.append(f"{fe.path}: {exc}")
        for digest, dup_files in by_sha.items():
            if len(dup_files) >= 2:
                dup_files.sort(key=lambda f: f.modified_ts)
                result.groups.append(
                    DuplicateGroup(sha256=digest, file_size=file_size, files=dup_files)
                )

    result.files_hashed = hashed_count
    result.groups.sort(key=lambda g: g.reclaimable_bytes, reverse=True)
    result.duplicate_copies = sum(g.count - 1 for g in result.groups)
    result.reclaimable_bytes = sum(g.reclaimable_bytes for g in result.groups)
    result.duration_seconds = time.perf_counter() - t0
    if progress_cb and not result.cancelled:
        progress_cb(to_hash_total, to_hash_total, "Duplicate scan complete")
    return result
