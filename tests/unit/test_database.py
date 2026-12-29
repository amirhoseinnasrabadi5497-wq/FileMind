"""Unit tests for SQLite database persistence: settings, activity logs, recent roots, batches."""

from pathlib import Path

from filemind.database import ActivityRepository, Database, OrganizationRepository, SettingsRepository
from filemind.models.file_models import OrganizationItemResult


def test_settings_persist_across_reopen(tmp_path: Path) -> None:
    db_file = tmp_path / "test.sqlite3"
    db1 = Database(db_file)
    s1 = SettingsRepository(db1)
    s1.set("theme", "deep_carbon")
    s1.set("follow_symlinks", False)
    s1.set("min_duplicate_size_bytes", 1024)
    db1.close()

    db2 = Database(db_file)
    s2 = SettingsRepository(db2)
    assert s2.get("theme") == "deep_carbon"
    assert s2.get("follow_symlinks") is False
    assert s2.get("min_duplicate_size_bytes") == 1024
    s2.reset_defaults()
    assert s2.get("theme") == "midnight_glass"
    db2.close()


def test_activity_and_organization_repositories(tmp_path: Path) -> None:
    db = Database(tmp_path / "hist.sqlite3")
    act = ActivityRepository(db)
    act.log("SCAN", "SUCCESS", "Scanned 10 files", root_path="D:\\demo", details={"count": 10})
    act.log("ORGANIZE", "FAILED", "Locked file", root_path="D:\\demo", details={"err": "locked"})
    act.upsert_recent_root("D:\\demo", 10, 5000)

    assert act.count() == 2
    assert len(act.list_records(action_filter="SCAN")) == 1
    assert len(act.list_records(status_filter="FAILED")) == 1
    assert len(act.list_records(search_text="Locked")) == 1
    assert act.get_recent_roots()[0]["path"] == "D:\\demo"

    org = OrganizationRepository(db)
    batch_id = org.create_batch(
        "D:\\demo",
        [
            OrganizationItemResult("D:\\demo\\a.png", "D:\\demo\\Images\\a.png", "Images", "moved"),
            OrganizationItemResult("D:\\demo\\b.txt", "D:\\demo\\Documents\\b.txt", "Documents", "failed", "denied"),
        ],
    )
    latest = org.get_latest_undoable_batch("D:\\demo")
    assert latest is not None and latest.batch_id == batch_id and latest.moved_count == 1
    assert len(org.get_moved_items(batch_id)) == 1
    org.mark_batch_undone(batch_id)
    assert org.get_latest_undoable_batch("D:\\demo") is None

    assert act.clear_all() == 2
    assert act.count() == 0
    db.close()
