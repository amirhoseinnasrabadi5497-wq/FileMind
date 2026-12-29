"""Main application window coordinating navigation, workers, themes, shortcuts, and glass backdrop."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QThreadPool, Qt
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPainter, QRadialGradient, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import APP_NAME, APP_VERSION, LARGE_SCAN_WARNING_COUNT, NAV_ITEMS
from filemind.models.file_models import (
    DuplicateScanResult,
    OrganizationBatchResult,
    OrganizationPlanItem,
    ScanResult,
    SearchQuery,
)
from filemind.services.app_service import AppService
from filemind.ui.components.dialogs import show_confirm_dialog
from filemind.ui.components.header_bar import HeaderBar
from filemind.ui.components.sidebar import Sidebar
from filemind.ui.pages.dashboard_page import DashboardPage
from filemind.ui.pages.duplicates_page import DuplicatesPage
from filemind.ui.pages.explorer_page import ExplorerPage
from filemind.ui.pages.history_page import HistoryPage
from filemind.ui.pages.insights_page import InsightsPage
from filemind.ui.pages.large_files_page import LargeFilesPage
from filemind.ui.pages.organizer_page import OrganizerPage
from filemind.ui.pages.search_page import SearchPage
from filemind.ui.pages.settings_page import SettingsPage
from filemind.ui.styles.theme import ThemePalette, build_stylesheet, get_palette
from filemind.utils.platform_win import apply_dwm_dark_titlebar
from filemind.workers import (
    BaseWorker,
    DuplicateWorker,
    HashWorker,
    LargeFilesWorker,
    OrganizeExecuteWorker,
    OrganizePreviewWorker,
    ScanWorker,
    SearchWorker,
    UndoOrganizeWorker,
)


class MainWindow(QMainWindow):
    def __init__(self, service: AppService) -> None:
        super().__init__()
        self.service = service
        self._pool = QThreadPool.globalInstance()
        self._active_worker: BaseWorker | None = None
        self._active_search_worker: SearchWorker | None = None
        self._active_hash_worker: HashWorker | None = None
        self._page_anim: QPropertyAnimation | None = None

        theme_key = str(self.service.get_setting("theme", "midnight_glass"))
        self._palette: ThemePalette = get_palette(theme_key)

        self.setWindowTitle(f"{APP_NAME} — Local File Intelligence")
        self.resize(1340, 840)
        self.setMinimumSize(1020, 660)

        ico_path = self.service.paths.assets_dir / "icons" / "filemind.ico"
        if ico_path.exists():
            self.setWindowIcon(QIcon(str(ico_path)))

        self._build_layout()
        self._bind_signals()
        self._bind_shortcuts()
        self.apply_theme(theme_key)

        # Optional user-configured default startup folder (empty by default; never auto-scans C:)
        default_root = str(self.service.get_setting("default_root", "")).strip()
        if default_root and Path(default_root).is_dir():
            self.set_active_root(default_root, auto_scan=False)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        apply_dwm_dark_titlebar(int(self.winId()), self._palette.caption_rgb)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        painter.fillRect(self.rect(), QColor(self._palette.bg_root))

        # Restrained architectural radial ambient depth for translucent dark cards
        grad_a = QRadialGradient(w * 0.16, h * 0.08, max(w, h) * 0.55)
        ga = QColor(self._palette.bg_glow_a)
        ga.setAlpha(155)
        grad_a.setColorAt(0.0, ga)
        grad_a.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(self.rect(), grad_a)

        grad_b = QRadialGradient(w * 0.90, h * 0.92, max(w, h) * 0.48)
        gb = QColor(self._palette.bg_glow_b)
        gb.setAlpha(135)
        grad_b.setColorAt(0.0, gb)
        grad_b.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(self.rect(), grad_b)
        painter.end()

    def _build_layout(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.sidebar = Sidebar()
        outer.addWidget(self.sidebar)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        self.header = HeaderBar()
        right_col.addWidget(self.header)

        self.stack = QStackedWidget()
        self.page_dashboard = DashboardPage(self.service)
        self.page_explorer = ExplorerPage(self.service)
        self.page_organizer = OrganizerPage(self.service)
        self.page_duplicates = DuplicatesPage(self.service)
        self.page_large_files = LargeFilesPage(self.service)
        self.page_search = SearchPage()
        self.page_insights = InsightsPage()
        self.page_history = HistoryPage(self.service)
        self.page_settings = SettingsPage(self.service)

        self._pages: dict[str, QWidget] = {
            "dashboard": self.page_dashboard,
            "explorer": self.page_explorer,
            "organizer": self.page_organizer,
            "duplicates": self.page_duplicates,
            "large_files": self.page_large_files,
            "search": self.page_search,
            "insights": self.page_insights,
            "history": self.page_history,
            "settings": self.page_settings,
        }
        for page in self._pages.values():
            self.stack.addWidget(page)

        self._page_opacity = QGraphicsOpacityEffect(self.stack)
        self._page_opacity.setOpacity(1.0)
        self.stack.setGraphicsEffect(self._page_opacity)

        right_col.addWidget(self.stack, 1)

        # Bottom status & progress strip
        strip = QFrame()
        strip.setObjectName("StatusStrip")
        strip.setFixedHeight(32)
        s_lay = QHBoxLayout(strip)
        s_lay.setContentsMargins(18, 0, 18, 0)
        s_lay.setSpacing(12)

        self.status_lbl = QLabel("Ready · Local offline mode")
        self.status_lbl.setObjectName("MutedLabel")
        s_lay.addWidget(self.status_lbl, 1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(220)
        self.progress_bar.setVisible(False)
        s_lay.addWidget(self.progress_bar)

        ver_lbl = QLabel(f"{APP_NAME} v{APP_VERSION}")
        ver_lbl.setObjectName("MutedLabel")
        s_lay.addWidget(ver_lbl)
        right_col.addWidget(strip)

        outer.addLayout(right_col, 1)

    def _bind_signals(self) -> None:
        self.sidebar.page_selected.connect(self.navigate_to)

        self.header.choose_root_clicked.connect(self.choose_root_folder)
        self.header.rescan_clicked.connect(self.start_scan)
        self.header.cancel_clicked.connect(self.cancel_active_task)
        self.header.quick_search_submitted.connect(self._on_quick_search)

        self.page_dashboard.choose_root_requested.connect(self.choose_root_folder)
        self.page_dashboard.open_root_requested.connect(lambda p: self.set_active_root(p, auto_scan=True))
        self.page_dashboard.navigate_requested.connect(self.navigate_to)
        self.page_dashboard.category_selected.connect(self._on_dashboard_category)

        self.page_explorer.choose_root_requested.connect(self.choose_root_folder)
        self.page_explorer.inspect_requested.connect(self.open_in_insights)

        self.page_organizer.choose_root_requested.connect(self.choose_root_folder)
        self.page_organizer.preview_requested.connect(self.start_organize_preview)
        self.page_organizer.execute_requested.connect(self.start_organize_execute)
        self.page_organizer.undo_requested.connect(self.start_organize_undo)

        self.page_duplicates.choose_root_requested.connect(self.choose_root_folder)
        self.page_duplicates.scan_duplicates_requested.connect(self.start_duplicate_scan)
        self.page_duplicates.inspect_requested.connect(self.open_in_insights)
        self.page_duplicates.files_recycled.connect(self._on_files_recycled)

        self.page_large_files.choose_root_requested.connect(self.choose_root_folder)
        self.page_large_files.analyze_requested.connect(self.start_large_files)
        self.page_large_files.inspect_requested.connect(self.open_in_insights)

        self.page_search.choose_root_requested.connect(self.choose_root_folder)
        self.page_search.search_requested.connect(self.start_search)
        self.page_search.inspect_requested.connect(self.open_in_insights)

        self.page_insights.hash_requested.connect(self.start_file_hash)
        self.page_settings.on_settings_saved = self.apply_theme  # type: ignore[method-assign]

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.choose_root_folder)
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self.header.search_input.setFocus)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.start_scan)
        QShortcut(QKeySequence("F5"), self, activated=self.start_scan)
        QShortcut(QKeySequence("Escape"), self, activated=self.cancel_active_task)
        for idx, (key, _, _) in enumerate(NAV_ITEMS, start=1):
            QShortcut(QKeySequence(f"Ctrl+{idx}"), self, activated=lambda k=key: self.navigate_to(k))

    def apply_theme(self, theme_key: str) -> None:
        self._palette = get_palette(theme_key)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(build_stylesheet(self._palette, str(self.service.paths.assets_dir)))
        apply_dwm_dark_titlebar(int(self.winId()), self._palette.caption_rgb)
        self.update()

    def navigate_to(self, key: str) -> None:
        widget = self._pages.get(key)
        if widget is None or self.stack.currentWidget() is widget:
            return
        self.sidebar.set_active(key)
        self.stack.setCurrentWidget(widget)

        if key == "history":
            self.page_history.refresh()
        elif key == "dashboard":
            self.page_dashboard.refresh_activity()
        elif key == "settings":
            self.page_settings.refresh_db_stats()
        elif key == "organizer":
            self.page_organizer.refresh_undo_state()

        if not bool(self.service.get_setting("reduced_motion", False)):
            anim = QPropertyAnimation(self._page_opacity, b"opacity", self)
            anim.setDuration(155)
            anim.setStartValue(0.65)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._page_anim = anim
            anim.start()
        else:
            self._page_opacity.setOpacity(1.0)

    def choose_root_folder(self) -> None:
        start = self.service.current_root or ""
        chosen = QFileDialog.getExistingDirectory(self, "Select Local Folder for FileMind", start)
        if chosen:
            self.set_active_root(chosen, auto_scan=True)

    def set_active_root(self, folder: str, *, auto_scan: bool = True) -> None:
        root = str(Path(folder).resolve())
        self.service.current_root = root
        self.service.invalidate_scan_cache()
        self.header.set_root_path(root)
        self.page_explorer.set_root(root)
        self.page_organizer.set_root(root)
        self.page_duplicates.set_root(root)
        self.page_large_files.set_root(root)
        self.page_search.set_root(root)
        self.status_lbl.setText(f"Active root: {root}")
        if auto_scan:
            self.start_scan()

    def _set_busy(self, busy: bool, message: str = "", indeterminate: bool = False) -> None:
        self.header.set_busy(busy)
        self.progress_bar.setVisible(busy)
        if busy:
            self.progress_bar.setRange(0, 0 if indeterminate else 100)
            if not indeterminate:
                self.progress_bar.setValue(0)
            self.status_lbl.setText(message or "Working...")
        elif message:
            self.status_lbl.setText(message)

    def _on_progress(self, current: int, total: int, message: str) -> None:
        if total <= 0:
            self.progress_bar.setRange(0, 0)
            self.status_lbl.setText(f"{message} ({current:,} processed)")
        else:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(min(current, total))
            self.status_lbl.setText(f"{message} ({current:,}/{total:,})")

    def _launch_primary_worker(self, worker: BaseWorker, start_msg: str, on_done) -> None:
        if self._active_worker is not None:
            self.status_lbl.setText("Another operation is currently running. Cancel it first.")
            return
        self._active_worker = worker
        self._set_busy(True, start_msg, indeterminate=True)

        def _finish(result) -> None:
            self._active_worker = None
            self._set_busy(False)
            on_done(result)

        def _fail(err_msg: str) -> None:
            self._active_worker = None
            self._set_busy(False, "Operation failed — check Activity History.")
            self.service.activity.log(
                "WORKER_ERROR",
                "FAILED",
                err_msg.splitlines()[0],
                root_path=self.service.current_root,
                details={"traceback": err_msg},
            )
            QMessageBox.critical(self, "Operation Error", err_msg.splitlines()[0])

        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(_finish)
        worker.signals.error.connect(_fail)
        self._pool.start(worker)

    def cancel_active_task(self) -> None:
        if self._active_worker is not None:
            self._active_worker.cancel()
            self.status_lbl.setText("Cancelling active operation...")
        if self._active_search_worker is not None:
            self._active_search_worker.cancel()
        if self._active_hash_worker is not None:
            self._active_hash_worker.cancel()

    def start_scan(self) -> None:
        root = self.service.current_root
        if not root:
            return
        if bool(self.service.get_setting("confirm_large_scan", True)):
            for rec in self.service.activity.get_recent_roots(limit=20):
                if Path(rec["path"]) == Path(root) and int(rec["total_files"]) > LARGE_SCAN_WARNING_COUNT:
                    proceed = show_confirm_dialog(
                        self,
                        "Large Folder Warning",
                        f"This folder contained {int(rec['total_files']):,} files on its last scan "
                        f"(above the {LARGE_SCAN_WARNING_COUNT:,}-file warning threshold). Continue scanning?",
                        root,
                        confirm_text="Continue Scan",
                    )
                    if not proceed:
                        return
                    break
        worker = ScanWorker(
            root,
            include_hidden=bool(self.service.get_setting("include_hidden", True)),
            follow_symlinks=bool(self.service.get_setting("follow_symlinks", False)),
            skip_system_dirs=bool(self.service.get_setting("skip_system_dirs", True)),
        )
        self._launch_primary_worker(worker, f"Scanning {root}...", self._on_scan_done)

    def _on_scan_done(self, result: ScanResult) -> None:
        self.service.record_scan(result)
        self.page_dashboard.update_scan_result(result)
        self.page_dashboard.refresh_recent_roots()
        self.page_explorer.refresh()
        self.status_lbl.setText(
            f"Scanned {result.total_files:,} files in {result.duration_seconds:.2f}s"
            if not result.cancelled
            else "Scan cancelled."
        )

    def start_organize_preview(self, root: str, recursive: bool, include_hidden: bool) -> None:
        worker = OrganizePreviewWorker(root, recursive=recursive, include_hidden=include_hidden)
        self._launch_primary_worker(
            worker,
            "Building organization preview...",
            lambda payload: self._on_org_preview_done(payload),
        )

    def _on_org_preview_done(self, payload: tuple[list[OrganizationPlanItem], list[str]]) -> None:
        plan, errors = payload
        self.page_organizer.display_plan(plan, errors)
        self.status_lbl.setText(f"Preview ready: {len(plan):,} file(s) evaluated.")

    def start_organize_execute(self, root: str, items: list[OrganizationPlanItem]) -> None:
        worker = OrganizeExecuteWorker(root, items)
        self._launch_primary_worker(
            worker,
            "Organizing files safely...",
            self._on_org_execute_done,
        )

    def _on_org_execute_done(self, result: OrganizationBatchResult) -> None:
        batch_id = self.service.organizations.create_batch(result.root_path, result.items)
        result.batch_id = batch_id
        status = "CANCELLED" if result.cancelled else ("WARNING" if result.failed_count else "SUCCESS")
        self.service.activity.log(
            "ORGANIZE",
            status,
            f"Moved {result.moved_count:,} file(s), {result.failed_count:,} failed (batch #{batch_id})",
            root_path=result.root_path,
            details={
                "batch_id": batch_id,
                "moved": result.moved_count,
                "skipped": result.skipped_count,
                "failed": result.failed_count,
                "errors": result.errors[:20],
            },
        )
        self.service.invalidate_scan_cache(result.root_path)
        self.page_organizer.display_execution_result(result)
        self.page_explorer.refresh()
        self.page_dashboard.refresh_activity()
        self.status_lbl.setText(f"Organization complete: {result.moved_count:,} moved.")

    def start_organize_undo(self, batch_id: int, root: str) -> None:
        moved_items = self.service.organizations.get_moved_items(batch_id)
        if not moved_items:
            return
        worker = UndoOrganizeWorker(root, moved_items)
        self._launch_primary_worker(
            worker,
            f"Undoing batch #{batch_id}...",
            lambda res: self._on_org_undo_done(batch_id, res),
        )

    def _on_org_undo_done(self, batch_id: int, result: OrganizationBatchResult) -> None:
        if result.moved_count > 0 or result.failed_count == 0:
            self.service.organizations.mark_batch_undone(batch_id)
        self.service.activity.log(
            "UNDO_ORGANIZE",
            "WARNING" if result.failed_count else "SUCCESS",
            f"Restored {result.moved_count:,} file(s) from batch #{batch_id}",
            root_path=result.root_path,
            details={"batch_id": batch_id, "errors": result.errors[:20]},
        )
        self.service.invalidate_scan_cache(result.root_path)
        self.page_organizer.banner.show_message(
            f"Restored {result.moved_count:,} file(s) from batch #{batch_id}.",
            "warning" if result.failed_count else "success",
        )
        self.page_organizer.refresh_undo_state()
        self.page_explorer.refresh()
        self.page_dashboard.refresh_activity()
        self.status_lbl.setText(f"Undo complete: {result.moved_count:,} restored.")

    def start_duplicate_scan(self, root: str, min_size_bytes: int) -> None:
        cached = (
            self.service.last_scan.files
            if self.service.last_scan
            and not self.service.last_scan.cancelled
            and Path(self.service.last_scan.root_path) == Path(root)
            else None
        )
        worker = DuplicateWorker(
            root,
            files=cached,
            min_size_bytes=min_size_bytes,
            include_hidden=bool(self.service.get_setting("include_hidden", True)),
            follow_symlinks=bool(self.service.get_setting("follow_symlinks", False)),
            skip_system_dirs=bool(self.service.get_setting("skip_system_dirs", True)),
        )
        self._launch_primary_worker(worker, "Detecting exact duplicates...", self._on_dup_done)

    def _on_dup_done(self, result: DuplicateScanResult) -> None:
        status = "CANCELLED" if result.cancelled else ("WARNING" if result.errors else "SUCCESS")
        self.service.activity.log(
            "DUPLICATE_SCAN",
            status,
            f"Found {len(result.groups):,} duplicate group(s) ({result.duplicate_copies:,} extra copies)",
            root_path=result.root_path,
            details={
                "groups": len(result.groups),
                "duplicate_copies": result.duplicate_copies,
                "reclaimable_bytes": result.reclaimable_bytes,
                "files_hashed": result.files_hashed,
                "duration_seconds": round(result.duration_seconds, 3),
            },
        )
        self.page_duplicates.display_result(result)
        self.page_dashboard.refresh_activity()
        self.status_lbl.setText(f"Found {len(result.groups):,} duplicate group(s).")

    def _on_files_recycled(self, count: int, total_bytes: int) -> None:
        self.page_explorer.refresh()
        self.page_dashboard.refresh_activity()
        self.status_lbl.setText(f"Moved {count:,} duplicate file(s) to Recycle Bin.")

    def start_large_files(self, root: str, min_bytes: int, limit: int | None) -> None:
        cached = (
            self.service.last_scan.files
            if self.service.last_scan
            and not self.service.last_scan.cancelled
            and Path(self.service.last_scan.root_path) == Path(root)
            else None
        )
        worker = LargeFilesWorker(
            root,
            files=cached,
            min_size_bytes=min_bytes,
            limit=limit,
            include_hidden=bool(self.service.get_setting("include_hidden", True)),
            follow_symlinks=bool(self.service.get_setting("follow_symlinks", False)),
            skip_system_dirs=bool(self.service.get_setting("skip_system_dirs", True)),
        )
        self._launch_primary_worker(worker, "Analyzing largest files...", self._on_large_done)

    def _on_large_done(self, payload: tuple[list, int, list[str]]) -> None:
        items, total_bytes, errors = payload
        self.page_large_files.display_results(items, total_bytes, errors)
        self.status_lbl.setText(f"Large files ready: {len(items):,} shown.")

    def start_search(self, root: str, query: SearchQuery) -> None:
        if self._active_search_worker is not None:
            self._active_search_worker.cancel()

        cached = (
            self.service.last_scan.files
            if self.service.last_scan
            and not self.service.last_scan.cancelled
            and Path(self.service.last_scan.root_path) == Path(root)
            else None
        )
        worker = SearchWorker(
            root,
            query,
            files=cached,
            include_hidden=bool(self.service.get_setting("include_hidden", True)),
            follow_symlinks=bool(self.service.get_setting("follow_symlinks", False)),
            skip_system_dirs=bool(self.service.get_setting("skip_system_dirs", True)),
        )
        self._active_search_worker = worker
        self.status_lbl.setText("Searching in background...")

        def _done(payload) -> None:
            if self._active_search_worker is worker:
                self._active_search_worker = None
            matches, errors, cancelled = payload
            self.page_search.display_results(matches, errors, cancelled)
            self.status_lbl.setText(f"Search finished: {len(matches):,} match(es).")

        worker.signals.finished.connect(_done)
        worker.signals.error.connect(lambda e: self.page_search.banner.show_message(e, "error"))
        self._pool.start(worker)

    def start_file_hash(self, file_path: str) -> None:
        if self._active_hash_worker is not None:
            self._active_hash_worker.cancel()
        worker = HashWorker(file_path)
        self._active_hash_worker = worker
        self.status_lbl.setText("Computing SHA-256 hash...")

        def _done(payload: dict) -> None:
            if self._active_hash_worker is worker:
                self._active_hash_worker = None
            self.page_insights.display_hash_result(payload)
            self.status_lbl.setText("SHA-256 computed." if not payload.get("cancelled") else "Hash cancelled.")

        worker.signals.progress.connect(lambda cur, tot, msg: self.status_lbl.setText(msg))
        worker.signals.finished.connect(_done)
        worker.signals.error.connect(
            lambda e: self.page_insights.banner.show_message(f"Hash failed: {e}", "error")
        )
        self._pool.start(worker)

    def open_in_insights(self, file_path: str) -> None:
        self.navigate_to("insights")
        self.page_insights.load_path(file_path)

    def _on_quick_search(self, text: str) -> None:
        self.navigate_to("search")
        self.page_search.apply_quick_query(text=text)

    def _on_dashboard_category(self, category: str) -> None:
        self.navigate_to("search")
        self.page_search.clear_filters()
        self.page_search.apply_quick_query(category=category)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.cancel_active_task()
        self._pool.waitForDone(2500)
        self.service.close()
        super().closeEvent(event)
