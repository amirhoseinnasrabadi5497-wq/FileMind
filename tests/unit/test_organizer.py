"""Unit tests for Smart Organizer preview, collision handling, safe execute, and undo."""

from pathlib import Path

from filemind.core.organizer import (
    build_organization_plan,
    execute_organization_plan,
    undo_organization_items,
)


def test_organizer_preview_collisions_execute_and_undo(tmp_path: Path) -> None:
    root = tmp_path / "messy"
    root.mkdir()
    (root / "photo.png").write_bytes(b"NEW_PHOTO")
    (root / "Images").mkdir()
    (root / "Images" / "photo.png").write_bytes(b"EXISTING_PHOTO")
    (root / "doc.pdf").write_bytes(b"PDF")
    (root / "sub").mkdir()
    (root / "sub" / "doc.pdf").write_bytes(b"SUB_PDF")

    plan, errors = build_organization_plan(root, recursive=True)
    assert not errors
    by_src = {Path(p.source_path): p for p in plan}

    p_photo = by_src[root / "photo.png"]
    assert p_photo.collision is True
    assert Path(p_photo.destination_path).name == "photo (1).png"

    # Both doc.pdf files must resolve to distinct paths via intra-batch reservation
    dests = {
        Path(by_src[root / "doc.pdf"].destination_path).name,
        Path(by_src[root / "sub" / "doc.pdf"].destination_path).name,
    }
    assert dests == {"doc.pdf", "doc (1).pdf"}

    res = execute_organization_plan(root, plan)
    assert res.moved_count == 3
    assert res.failed_count == 0
    # Original existing photo must remain intact!
    assert (root / "Images" / "photo.png").read_bytes() == b"EXISTING_PHOTO"
    assert (root / "Images" / "photo (1).png").read_bytes() == b"NEW_PHOTO"

    # Undo restores everything cleanly
    undo_res = undo_organization_items(root, [i for i in res.items if i.status == "moved"])
    assert undo_res.moved_count == 3
    assert undo_res.failed_count == 0
    assert (root / "photo.png").read_bytes() == b"NEW_PHOTO"
    assert (root / "doc.pdf").read_bytes() == b"PDF"
    assert (root / "sub" / "doc.pdf").read_bytes() == b"SUB_PDF"


def test_organizer_blocks_protected_system_path() -> None:
    plan, errors = build_organization_plan("C:\\Windows\\System32")
    assert plan == []
    assert errors
    assert "protected" in errors[0].lower()
