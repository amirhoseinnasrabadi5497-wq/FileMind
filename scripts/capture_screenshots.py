"""Launch FileMind on a synthetic workspace and capture real UI screenshots for visual QA."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication

from filemind.config import AppPaths
from filemind.core.duplicates import find_duplicates
from filemind.core.large_files import analyze_large_files
from filemind.core.organizer import build_organization_plan
from filemind.core.scanner import scan_directory
from filemind.core.search import search_files
from filemind.models.file_models import SearchQuery
from filemind.services.app_service import AppService
from filemind.ui.main_window import MainWindow


def build_demo_workspace(base: Path) -> Path:
    if base.exists():
        shutil.rmtree(base)
    for sub in ("Projects", "Media", "Downloads", "Backups"):
        (base / sub).mkdir(parents=True, exist_ok=True)

    # Create a real crisp PNG sample image for File Insights preview
    img = Image.new("RGB", (480, 300), (10, 17, 32))
    draw = ImageDraw.Draw(img)
    draw.rectangle([28, 28, 452, 272], outline=(34, 211, 238), width=3)
    draw.ellipse([140, 70, 340, 230], outline=(47, 129, 247), width=6)
    draw.ellipse([190, 110, 290, 190], fill=(34, 211, 238))
    img.save(base / "Media" / "brand_concept_v2.png")

    # Root files for Smart Organizer preview (including collision test)
    (base / "Images").mkdir()
    (base / "Images" / "cover.png").write_bytes(b"EXISTING_COVER" * 1200)
    (base / "cover.png").write_bytes(b"NEW_COVER" * 1500)
    (base / "Q4_Financial_Summary.pdf").write_bytes(b"%PDF-1.7\n" + b"X" * 820_000)
    (base / "release_notes.md").write_text(
        "# FileMind v1.0.0\n\n- Offline local scanning\n- Streaming SHA-256 deduplication\n- Collision-safe Smart Organizer\n",
        encoding="utf-8",
    )
    (base / "product_demo.mp4").write_bytes(b"\x00\x00\x00\x18ftyp" + b"V" * 4_500_000)
    (base / "synth_loop.flac").write_bytes(b"fLaC" + b"A" * 1_800_000)
    (base / "workspace_archive.zip").write_bytes(b"PK\x03\x04" + b"Z" * 2_900_000)
    (base / "analytics_pipeline.py").write_text(
        "from pathlib import Path\n\ndef summarize(root: Path) -> int:\n    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())\n",
        encoding="utf-8",
    )
    (base / "LocalToolSetup_x64.exe").write_bytes(b"MZ" + b"I" * 3_400_000)
    (base / "telemetry_schema.json").write_text('{"mode": "local_only", "cloud": false}\n', encoding="utf-8")

    # Duplicate groups across folders
    dup1 = b"ARCHITECTURE_SLIDE_DECK_V3_" * 30_000
    (base / "Projects" / "deck_final.pptx").write_bytes(dup1)
    (base / "Downloads" / "deck_final_copy.pptx").write_bytes(dup1)
    (base / "Backups" / "deck_backup.pptx").write_bytes(dup1)

    dup2 = b"RAW_AUDIO_MASTER_TAKE_04_" * 20_000
    (base / "Media" / "take_04.wav").write_bytes(dup2)
    (base / "Backups" / "take_04_old.wav").write_bytes(dup2)

    # Extra files for rich charts
    for i in range(14):
        (base / "Media" / f"frame_{i:02d}.jpg").write_bytes(b"\xff\xd8" + b"P" * (45_000 + i * 9_000))
    for i in range(10):
        (base / "Projects" / f"module_{i:02d}.py").write_text(f"VALUE = {i}\n" * 40, encoding="utf-8")
    for i in range(8):
        (base / "Downloads" / f"spec_{i:02d}.pdf").write_bytes(b"%PDF" + b"D" * (30_000 + i * 15_000))
    return base


def grab(app: QApplication, win: MainWindow, out_path: Path) -> None:
    for _ in range(6):
        app.processEvents()
    pixmap = win.grab()
    pixmap.save(str(out_path), "PNG")
    print(f"Captured {out_path.name} ({pixmap.width()}x{pixmap.height()})")


def main() -> None:
    shots_dir = ROOT / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    demo_dir = ROOT / ".demo_workspace"
    data_dir = ROOT / ".demo_data"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    build_demo_workspace(demo_dir)

    app = QApplication(sys.argv)
    paths = AppPaths(
        base_dir=ROOT,
        data_dir=data_dir,
        db_path=data_dir / "filemind.sqlite3",
        logs_dir=data_dir / "logs",
        log_path=data_dir / "logs" / "filemind.log",
        assets_dir=ROOT / "assets",
    )
    service = AppService(paths=paths)
    service.save_settings({"reduced_motion": True})
    win = MainWindow(service)
    win.resize(1340, 840)
    win.show()

    # Empty dashboard first
    grab(app, win, shots_dir / "00_dashboard_empty.png")

    # Populate with real engine results
    win.set_active_root(str(demo_dir), auto_scan=False)
    scan_res = scan_directory(demo_dir)
    service.record_scan(scan_res)
    win.page_dashboard.update_scan_result(scan_res)
    win.navigate_to("dashboard")
    grab(app, win, shots_dir / "01_dashboard.png")

    win.navigate_to("explorer")
    grab(app, win, shots_dir / "02_explorer.png")

    plan, p_errs = build_organization_plan(demo_dir, recursive=False)
    win.page_organizer.display_plan(plan, p_errs)
    win.navigate_to("organizer")
    grab(app, win, shots_dir / "03_organizer.png")

    dup_res = find_duplicates(demo_dir, files=scan_res.files)
    service.activity.log(
        "DUPLICATE_SCAN",
        "SUCCESS",
        f"Found {len(dup_res.groups)} duplicate groups ({dup_res.duplicate_copies} extra copies)",
        root_path=str(demo_dir),
        details={"groups": len(dup_res.groups), "reclaimable_bytes": dup_res.reclaimable_bytes},
    )
    win.page_duplicates.display_result(dup_res)
    win.navigate_to("duplicates")
    grab(app, win, shots_dir / "04_duplicates.png")

    large, total, l_errs = analyze_large_files(demo_dir, files=scan_res.files, limit=50)
    win.page_large_files.display_results(large, total, l_errs)
    win.navigate_to("large_files")
    grab(app, win, shots_dir / "05_large_files.png")

    matches, s_errs, cancelled = search_files(demo_dir, SearchQuery(text=".py"), files=scan_res.files)
    win.page_search.query_edit.setText(".py")
    win.page_search.display_results(matches, s_errs, cancelled)
    win.navigate_to("search")
    grab(app, win, shots_dir / "06_search.png")

    win.open_in_insights(str(demo_dir / "release_notes.md"))
    win.start_file_hash(str(demo_dir / "release_notes.md"))
    for _ in range(15):
        app.processEvents()
    from filemind.core.hasher import compute_sha256
    win.page_insights.display_hash_result({
        "path": str((demo_dir / "release_notes.md").resolve()),
        "sha256": compute_sha256(demo_dir / "release_notes.md"),
        "cancelled": False,
    })
    grab(app, win, shots_dir / "07_insights.png")

    win.page_history.refresh()
    win.navigate_to("history")
    grab(app, win, shots_dir / "08_history.png")

    win.navigate_to("settings")
    grab(app, win, shots_dir / "09_settings.png")

    win.close()
    shutil.rmtree(demo_dir, ignore_errors=True)
    shutil.rmtree(data_dir, ignore_errors=True)
    print(f"All screenshots saved to {shots_dir}")


if __name__ == "__main__":
    main()
