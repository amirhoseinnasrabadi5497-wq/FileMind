"""Unit tests for path containment, protected system guards, and collision-safe naming."""

from pathlib import Path

import pytest

from filemind.utils.safety import (
    SafetyError,
    is_protected_system_path,
    is_within_root,
    make_unique_path,
    validate_safe_move,
)


def test_root_containment(tmp_path: Path) -> None:
    root = tmp_path / "root"
    child = root / "nested" / "a.txt"
    outside = tmp_path / "other" / "b.txt"
    assert is_within_root(child, root)
    assert is_within_root(root, root)
    assert not is_within_root(outside, root)
    assert not is_within_root(root / ".." / "other" / "b.txt", root)


def test_protected_system_paths(tmp_path: Path) -> None:
    prot, _ = is_protected_system_path(Path("C:\\"))
    assert prot
    prot_win, _ = is_protected_system_path(Path("C:\\Windows\\System32"))
    assert prot_win
    prot_pf, _ = is_protected_system_path(Path("C:\\Program Files"))
    assert prot_pf
    # Normal temp path must NOT be blocked
    prot_tmp, _ = is_protected_system_path(tmp_path / "my_docs")
    assert not prot_tmp


def test_collision_safe_unique_path(tmp_path: Path) -> None:
    target = tmp_path / "report.pdf"
    target.write_text("existing", encoding="utf-8")
    (tmp_path / "report (1).pdf").write_text("existing1", encoding="utf-8")

    reserved: set[str] = set()
    p1, col1 = make_unique_path(target, reserved=reserved)
    assert col1 is True
    assert p1.name == "report (2).pdf"

    p2, col2 = make_unique_path(target, reserved=reserved)
    assert col2 is True
    assert p2.name == "report (3).pdf"


def test_validate_safe_move_blocks_overwrite_and_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    src = root / "a.txt"
    src.write_text("src", encoding="utf-8")
    dst_existing = root / "b.txt"
    dst_existing.write_text("dst", encoding="utf-8")

    with pytest.raises(SafetyError):
        validate_safe_move(src, dst_existing, root)

    with pytest.raises(SafetyError):
        validate_safe_move(src, tmp_path / "escape.txt", root)
