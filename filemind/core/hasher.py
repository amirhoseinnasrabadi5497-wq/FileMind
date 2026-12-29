"""Streaming SHA-256 and fast partial-hash helpers."""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable
from pathlib import Path

from filemind.constants import HASH_CHUNK_SIZE, PARTIAL_HASH_BYTES


class HashCancelledError(Exception):
    """Raised internally when hashing is interrupted via cancel_event."""


def compute_partial_hash(
    path: Path | str,
    file_size: int,
    sample_bytes: int = PARTIAL_HASH_BYTES,
    cancel_event: threading.Event | None = None,
) -> str:
    """Hash size + head + tail bytes to quickly reject non-duplicate files."""
    h = hashlib.sha256()
    h.update(str(file_size).encode("ascii"))
    h.update(b":")
    with open(path, "rb") as fh:
        head = fh.read(sample_bytes)
        if cancel_event and cancel_event.is_set():
            raise HashCancelledError()
        h.update(head)
        if file_size > sample_bytes:
            tail_offset = max(sample_bytes, file_size - sample_bytes)
            fh.seek(tail_offset)
            tail = fh.read(sample_bytes)
            if cancel_event and cancel_event.is_set():
                raise HashCancelledError()
            h.update(tail)
    return h.hexdigest()


def compute_sha256(
    path: Path | str,
    chunk_size: int = HASH_CHUNK_SIZE,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int], None] | None = None,
) -> str:
    """Stream a file in fixed-size chunks to compute its exact SHA-256 digest."""
    target = Path(path)
    total_size = 0
    if progress_cb is not None:
        try:
            total_size = target.stat().st_size
        except OSError:
            total_size = 0

    h = hashlib.sha256()
    read_total = 0
    with open(target, "rb") as fh:
        while True:
            if cancel_event and cancel_event.is_set():
                raise HashCancelledError()
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
            read_total += len(chunk)
            if progress_cb is not None:
                progress_cb(read_total, total_size)
    return h.hexdigest()
