"""Unit tests for streaming SHA-256 hashing and cancellation."""

import hashlib
import threading
from pathlib import Path

import pytest

from filemind.core.hasher import HashCancelledError, compute_partial_hash, compute_sha256


def test_streaming_sha256_matches_stdlib(tmp_path: Path) -> None:
    data = (b"FileMind-Chunk-Test-" * 15000) + b"TAIL"
    f = tmp_path / "big.bin"
    f.write_bytes(data)

    expected = hashlib.sha256(data).hexdigest()
    actual = compute_sha256(f, chunk_size=4096)
    assert actual == expected


def test_sha256_progress_and_cancel(tmp_path: Path) -> None:
    f = tmp_path / "cancel.bin"
    f.write_bytes(b"A" * 100_000)
    calls: list[tuple[int, int]] = []
    digest = compute_sha256(f, chunk_size=25_000, progress_cb=lambda c, t: calls.append((c, t)))
    assert len(digest) == 64
    assert calls[-1][0] == 100_000

    evt = threading.Event()
    evt.set()
    with pytest.raises(HashCancelledError):
        compute_sha256(f, chunk_size=1024, cancel_event=evt)


def test_partial_hash_distinguishes_tail(tmp_path: Path) -> None:
    head = b"X" * 300_000
    f1 = tmp_path / "f1.bin"
    f2 = tmp_path / "f2.bin"
    f1.write_bytes(head + b"END_ONE")
    f2.write_bytes(head + b"END_TWO")
    assert compute_partial_hash(f1, f1.stat().st_size) != compute_partial_hash(f2, f2.stat().st_size)
