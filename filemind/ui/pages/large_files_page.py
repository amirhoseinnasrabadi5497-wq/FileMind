"""Large Files Analyzer page: biggest files, proportional size bars, reveal, CSV export."""

from __future__ import annotations

import csv
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from filemind.models.file_models import FileEntry
from filemind.services.app_service import AppService
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    SizeBarDelegate,
    SortableItem,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes, format_date_short
from filemind.utils.icons import get_category_icon, get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer


class LargeFilesPage(QWidget):
    choose_root_requested = Signal()
    analyze_requested = Signal(str, int, object)  # root, min_bytes, limit_or_none
    inspect_requested = Signal(str)

    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._root = ""
        self._items: list[FileEntry] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "Large Files Analyzer",
            "Identify the biggest space consumers inside your selected folder.",
        )
        self.btn_export = QPushButton("Export CSV")
        self.btn_export.setIcon(get_icon("download", "#CBD5E1", size=14))
        self.btn_export.setEnabled(False)
        self.btn_export.clicked.connect(self._export_csv)
        header.add_action(self.btn_export)

        self.btn_analyze = QPushButton("Analyze")
        self.btn_analyze.setObjectName("PrimaryButton")
        self.btn_analyze.setIcon(get_icon("bars", "#FFFFFF", size=15))
        self.btn_analyze.clicked.connect(self._on_analyze)
        header.add_action(self.btn_analyze)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        filters = GlassCard()
        f_lay = QHBoxLayout(filters)
        f_lay.setContentsMargins(14, 10, 14, 10)
        f_lay.setSpacing(12)

        f_lay.addWidget(QLabel("Minimum size:"))
        self.min_size_combo = QComboBox()
        self.min_size_combo.addItem("Any size", 0)
        self.min_size_combo.addItem(">= 1 MB", 1024 ** 2)
        self.min_size_combo.addItem(">= 10 MB", 10 * 1024 ** 2)
        self.min_size_combo.addItem(">= 100 MB", 100 * 1024 ** 2)
        self.min_size_combo.addItem(">= 1 GB", 1024 ** 3)
        f_lay.addWidget(self.min_size_combo)

        f_lay.addSpacing(12)
        f_lay.addWidget(QLabel("Show top:"))
        self.limit_combo = QComboBox()
        self.limit_combo.addItem("50 files", 50)
        self.limit_combo.addItem("100 files", 100)
        self.limit_combo.addItem("250 files", 250)
        self.limit_combo.addItem("500 files", 500)
        self.limit_combo.addItem("All files", None)
        self.limit_combo.setCurrentIndex(1)
        f_lay.addWidget(self.limit_combo)
        f_lay.addStretch(1)
        layout.addWidget(filters)

        self.empty_state = EmptyStateWidget(
            "bars",
            "Analyze largest files",
            "Select a folder and click Analyze to rank the largest files by disk usage.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        layout.addWidget(self.empty_state, 1)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["File Name", "Category", "Size", "% of Folder", "Modified", "Full Path"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.cellDoubleClicked.connect(lambda r, _c: self._reveal_row(r))
        self.table.setItemDelegateForColumn(2, SizeBarDelegate(Qt.ItemDataRole.UserRole + 1, self.table))
        self.table.setColumnWidth(0, 230)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 130)
        self.table.setColumnWidth(3, 96)
        self.table.setColumnWidth(4, 135)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setVisible(False)
        layout.addWidget(self.table, 1)

        self.footer_lbl = QLabel("")
        self.footer_lbl.setObjectName("MutedLabel")
        layout.addWidget(self.footer_lbl)

    def set_root(self, root_path: str) -> None:
        self._root = root_path
        self.btn_analyze.setEnabled(bool(root_path))
        self.empty_state.action_btn.setVisible(not bool(root_path))

    def _on_analyze(self) -> None:
        if not self._root:
            self.choose_root_requested.emit()
            return
        min_bytes = int(self.min_size_combo.currentData() or 0)
        limit = self.limit_combo.currentData()
        self.analyze_requested.emit(self._root, min_bytes, limit)

    def display_results(self, items: list[FileEntry], total_bytes: int, errors: list[str]) -> None:
        self._items = items
        if errors:
            self.banner.show_message(f"{len(errors)} unreadable item(s) skipped.", "warning")
        else:
            self.banner.clear()

        if not items:
            self.table.setVisible(False)
            self.empty_state.setVisible(True)
            self.empty_state.set_content("No files match size filter", "Try lowering the minimum file size threshold.")
            self.btn_export.setEnabled(False)
            self.footer_lbl.setText("")
            return

        self.empty_state.setVisible(False)
        self.table.setVisible(True)
        self.btn_export.setEnabled(True)

        max_size = max(f.size for f in items) or 1
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(items))

        for row_idx, fe in enumerate(items):
            name_it = SortableItem(fe.name, fe.name.lower())
            name_it.setIcon(get_category_icon(fe.category, 16))
            name_it.setData(Qt.ItemDataRole.UserRole + 2, fe.path)
            self.table.setItem(row_idx, 0, name_it)
            self.table.setItem(row_idx, 1, SortableItem(fe.category, fe.category.lower()))

            size_it = SortableItem(format_bytes(fe.size), fe.size)
            size_it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            size_it.setData(Qt.ItemDataRole.UserRole + 1, fe.size / max_size)
            self.table.setItem(row_idx, 2, size_it)

            pct = (fe.size / total_bytes * 100.0) if total_bytes > 0 else 0.0
            pct_it = SortableItem(f"{pct:.2f}%", pct)
            pct_it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 3, pct_it)

            self.table.setItem(row_idx, 4, SortableItem(format_date_short(fe.modified_ts), fe.modified_ts))
            path_it = SortableItem(fe.path, fe.path.lower())
            path_it.setToolTip(fe.path)
            self.table.setItem(row_idx, 5, path_it)

        self.table.setSortingEnabled(True)
        self.table.sortItems(2, Qt.SortOrder.DescendingOrder)
        shown_bytes = sum(f.size for f in items)
        self.footer_lbl.setText(
            f"Showing {len(items):,} file(s) totaling {format_bytes(shown_bytes)} "
            f"(root total: {format_bytes(total_bytes)})"
        )

    def _row_path(self, row: int) -> Path | None:
        item = self.table.item(row, 0)
        if not item:
            return None
        raw = item.data(Qt.ItemDataRole.UserRole + 2)
        return Path(raw) if raw else None

    def _reveal_row(self, row: int) -> None:
        p = self._row_path(row)
        if p:
            reveal_in_explorer(p)

    def _show_context_menu(self, pos) -> None:
        row = self.table.currentRow()
        p = self._row_path(row)
        if not p:
            return
        menu = QMenu(self)
        a_open = QAction("Open File", self)
        a_open.triggered.connect(lambda: open_file_native(p))
        menu.addAction(a_open)
        a_rev = QAction("Open Containing Folder", self)
        a_rev.triggered.connect(lambda: reveal_in_explorer(p))
        menu.addAction(a_rev)
        a_ins = QAction("Inspect in File Insights", self)
        a_ins.triggered.connect(lambda: self.inspect_requested.emit(str(p)))
        menu.addAction(a_ins)
        menu.addSeparator()
        a_cp = QAction("Copy Full Path", self)
        a_cp.triggered.connect(lambda: QGuiApplication.clipboard().setText(str(p)))
        menu.addAction(a_cp)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _export_csv(self) -> None:
        if not self._items:
            return
        default_dir = str(self._service.paths.data_dir)
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Large Files Report",
            f"{default_dir}\\filemind-large-files.csv",
            "CSV Files (*.csv)",
        )
        if not out_path:
            return
        try:
            with open(out_path, "w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.writer(fh)
                writer.writerow(["Name", "Category", "Size Bytes", "Size Human", "Modified", "Path"])
                for fe in self._items:
                    writer.writerow([
                        fe.name,
                        fe.category,
                        fe.size,
                        format_bytes(fe.size),
                        format_date_short(fe.modified_ts),
                        fe.path,
                    ])
            self._service.activity.log(
                "EXPORT_CSV",
                "SUCCESS",
                f"Exported {len(self._items):,} large file entries to CSV",
                root_path=self._root,
                details={"output_path": out_path},
            )
            self.banner.show_message(f"Exported CSV report to {out_path}", "success")
        except OSError as exc:
            QMessageBox.warning(self, "Export Failed", str(exc))
