"""UI smoke test verifying MainWindow, all 9 pages, theme switching, and live data binding."""

from pathlib import Path

from filemind.config import AppPaths
from filemind.core.duplicates import find_duplicates
from filemind.core.large_files import analyze_large_files
from filemind.core.organizer import build_organization_plan
from filemind.core.scanner import scan_directory
from filemind.core.search import search_files
from filemind.models.file_models import SearchQuery
from filemind.services.app_service import AppService
from filemind.ui.main_window import MainWindow


def test_main_window_mounts_all_pages_and_binds_data(qapp, tmp_path: Path, sample_tree: Path) -> None:
    data_dir = tmp_path / "fm_data"
    logs_dir = data_dir / "logs"
    paths = AppPaths(
        base_dir=Path.cwd(),
        data_dir=data_dir,
        db_path=data_dir / "filemind.sqlite3",
        logs_dir=logs_dir,
        log_path=logs_dir / "filemind.log",
        assets_dir=Path.cwd() / "assets",
    )
    service = AppService(paths=paths)
    win = MainWindow(service)
    try:
        # Navigate across every page
        for key in ("dashboard", "explorer", "organizer", "duplicates", "large_files", "search", "insights", "history", "settings"):
            win.navigate_to(key)
            qapp.processEvents()

        # Apply all themes live
        for theme_key in ("obsidian_slate", "deep_carbon", "midnight_glass"):
            win.apply_theme(theme_key)

        # Populate with real engine results
        win.set_active_root(str(sample_tree), auto_scan=False)
        scan_res = scan_directory(sample_tree)
        service.record_scan(scan_res)
        win.page_dashboard.update_scan_result(scan_res)
        assert win.page_dashboard.card_files.value_widget.text() == "13"

        assert win.page_explorer.table.rowCount() >= 8

        plan, errs = build_organization_plan(sample_tree)
        win.page_organizer.display_plan(plan, errs)
        assert win.page_organizer.table.rowCount() == len(plan)

        dups = find_duplicates(sample_tree, files=scan_res.files)
        win.page_duplicates.display_result(dups)
        assert win.page_duplicates.tree.topLevelItemCount() == 1

        top, total, l_errs = analyze_large_files(sample_tree, files=scan_res.files)
        win.page_large_files.display_results(top, total, l_errs)
        assert win.page_large_files.table.rowCount() == len(top)

        matches, s_errs, cancelled = search_files(sample_tree, SearchQuery(text="pdf"), files=scan_res.files)
        win.page_search.display_results(matches, s_errs, cancelled)
        assert win.page_search.table.rowCount() == 1

        win.open_in_insights(str(sample_tree / "script.py"))
        assert win.page_insights.name_lbl.text() == "script.py"

        win.page_history.refresh()
        assert win.page_history.table.rowCount() >= 1
    finally:
        win.close()
