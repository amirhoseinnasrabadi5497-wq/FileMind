"""Unit tests for exact duplicate detection including partial-hash stage."""

from pathlib import Path

from filemind.core.duplicates import find_duplicates


def test_find_duplicates_exact_only(sample_tree: Path) -> None:
    res = find_duplicates(sample_tree, min_size_bytes=1)
    assert not res.cancelled
    assert len(res.groups) == 1
    grp = res.groups[0]
    assert grp.count == 2
    names = sorted(f.name for f in grp.files)
    assert names == ["copy1.txt", "copy2.txt"]
    assert res.duplicate_copies == 1
    assert res.reclaimable_bytes == grp.file_size


def test_find_duplicates_large_partial_hash_path(tmp_path: Path) -> None:
    # > 256 KiB triggers Stage 2 partial hash pre-filtering before Stage 3 full SHA-256
    base = b"0123456789ABCDEF" * 20_000  # 320,000 bytes
    (tmp_path / "dup_a.bin").write_bytes(base)
    (tmp_path / "dup_b.bin").write_bytes(base)
    # Same head & tail, mutated middle byte — must NOT be grouped as duplicate!
    mutated = bytearray(base)
    mutated[len(mutated) // 2] ^= 0xFF
    (tmp_path / "near_miss.bin").write_bytes(bytes(mutated))

    res = find_duplicates(tmp_path, min_size_bytes=1)
    assert len(res.groups) == 1
    assert sorted(f.name for f in res.groups[0].files) == ["dup_a.bin", "dup_b.bin"]


def test_find_duplicates_zero_byte_filter(tmp_path: Path) -> None:
    (tmp_path / "e1.txt").write_bytes(b"")
    (tmp_path / "e2.txt").write_bytes(b"")

    res_skip = find_duplicates(tmp_path, min_size_bytes=1)
    assert len(res_skip.groups) == 0

    res_inc = find_duplicates(tmp_path, min_size_bytes=0)
    assert len(res_inc.groups) == 1
    assert res_inc.groups[0].count == 2
