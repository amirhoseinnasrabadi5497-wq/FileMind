"""Unit tests for File Insights metadata and preview extraction."""

from pathlib import Path

from filemind.core.insights import inspect_file


def test_inspect_text_file(tmp_path: Path) -> None:
    f = tmp_path / "readme.md"
    f.write_text("# Hello FileMind\nLine 2\n", encoding="utf-8")

    info = inspect_file(f)
    assert info.error is None
    assert info.extension == ".md"
    assert info.category == "Documents"
    assert info.size > 0
    assert info.text_preview is not None
    assert "Hello FileMind" in info.text_preview
    assert info.sha256 is None  # never computed until requested


def test_inspect_binary_and_missing(tmp_path: Path) -> None:
    b = tmp_path / "bin.exe"
    b.write_bytes(b"MZ\x00\x00\x90\x00")
    info_bin = inspect_file(b)
    assert info_bin.text_preview is None

    missing = inspect_file(tmp_path / "does_not_exist.txt")
    assert missing.error is not None
