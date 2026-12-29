"""Shared pytest fixtures using isolated temporary directories on D:."""

from __future__ import annotations

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def sample_tree(tmp_path: Path) -> Path:
    """Create a synthetic folder tree with files across categories and duplicates."""
    root = tmp_path / "workspace"
    (root / "sub_a").mkdir(parents=True)
    (root / "sub_b").mkdir(parents=True)

    (root / "photo.png").write_bytes(b"PNGDATA" * 100)
    (root / "report.pdf").write_bytes(b"PDFDOC" * 50)
    (root / "clip.mp4").write_bytes(b"VIDDATA" * 200)
    (root / "song.mp3").write_bytes(b"AUDDATA" * 80)
    (root / "backup.tar.gz").write_bytes(b"TARGZ" * 40)
    (root / "script.py").write_text("print('hello filemind')\n", encoding="utf-8")
    (root / "setup.exe").write_bytes(b"MZ" + b"0" * 120)
    (root / "notes.xyz").write_bytes(b"mystery bytes")
    (root / ".hidden_note").write_text("secret dotfile", encoding="utf-8")
    (root / "empty.txt").write_bytes(b"")

    dup_payload = b"DUPLICATE_CONTENT_BLOCK_" * 100
    (root / "sub_a" / "copy1.txt").write_bytes(dup_payload)
    (root / "sub_b" / "copy2.txt").write_bytes(dup_payload)

    # Same size as dup_payload, different bytes — must NOT be flagged duplicate
    diff_payload = b"DIFFERENT_CONTENT_BLOCK_" * 100
    assert len(diff_payload) == len(dup_payload)
    (root / "sub_b" / "same_size_diff.txt").write_bytes(diff_payload)
    return root
