"""Unit tests for filesystem scanning, permission handling, symlink safety, and cancellation."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from unittest.mock import patch

from filemind.core.scanner import list_directory_children, scan_directory


def test_scan_directory_metrics(sample_tree: Path) -> None:
    res = scan_directory(sample_tree, include_hidden=True)
    assert not res.cancelled
    assert res.total_files == 13
    assert res.total_folders == 2
    assert res.category_counts["Images"] == 1
    assert res.category_counts["Documents"] == 5  # report.pdf + copy1 + copy2 + same_size_diff + empty.txt
    assert res.category_counts["Archives"] == 1
    assert res.category_counts["Installers"] == 1
    assert res.total_size == sum(f.size for f in res.files)


def test_scan_excludes_hidden_when_disabled(sample_tree: Path) -> None:
    res = scan_directory(sample_tree, include_hidden=False)
    names = {f.name for f in res.files}
    assert ".hidden_note" not in names


def test_scan_handles_missing_and_permission_errors(tmp_path: Path) -> None:
    missing = scan_directory(tmp_path / "nope")
    assert missing.errors

    root = tmp_path / "restricted"
    root.mkdir()
    ok_dir = root / "ok"
    ok_dir.mkdir()
    (ok_dir / "file.txt").write_text("hi", encoding="utf-8")
    locked_dir = root / "locked"
    locked_dir.mkdir()

    real_scandir = os.scandir

    def fake_scandir(path):
        if Path(path) == locked_dir:
            raise PermissionError("Access is denied")
        return real_scandir(path)

    with patch("filemind.core.scanner.os.scandir", side_effect=fake_scandir):
        res = scan_directory(root)
    assert res.total_files == 1
    assert any("Permission denied" in err for err in res.errors)


def test_scan_skips_reparse_point_directories(tmp_path: Path) -> None:
    root = tmp_path / "links_root"
    root.mkdir()
    (root / "normal.txt").write_text("ok", encoding="utf-8")
    junction = root / "junction_dir"
    junction.mkdir()
    (junction / "inside.txt").write_text("should be skipped", encoding="utf-8")

    # Simulate NTFS junction via os.path.isjunction so test runs without admin privileges
    real_isjunction = os.path.isjunction

    def fake_isjunction(path):
        if Path(path).resolve() == junction.resolve():
            return True
        return real_isjunction(path)

    with patch("filemind.core.scanner.os.path.isjunction", side_effect=fake_isjunction):
        res = scan_directory(root, follow_symlinks=False)
    names = {f.name for f in res.files}
    assert "normal.txt" in names
    assert "inside.txt" not in names
    assert res.skipped_symlinks >= 1


def test_scan_cancellation_and_list_children(sample_tree: Path) -> None:
    evt = threading.Event()
    evt.set()
    res = scan_directory(sample_tree, cancel_event=evt)
    assert res.cancelled is True

    children, errors = list_directory_children(sample_tree, include_hidden=True)
    assert not errors
    assert children[0].is_dir is True  # folders sorted first
