"""Intelligent Search page: background filename, wildcard, extension, category, size, and date filtering."""

from __future__ import annotations

from datetime import datetime, time
from pathlib import Path

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import CATEGORIES
from filemind.core.search import parse_extensions
from filemind.models.file_models import FileEntry, SearchQuery
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    SortableItem,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes, format_date_short, parse_size_input
from filemind.utils.icons import get_category_icon, get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer


class SearchPage(QWidget):
    choose_root_requested = Signal()
    search_requested = Signal(str, object)  # root, SearchQuery
    inspect_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._root = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "Intelligent Search",
            "Filter files by name, wildcard pattern, extension, category, size range, and modified date.",
        )
        btn_clear = QPushButton("Clear Filters")
        btn_clear.setObjectName("GhostButton")
        btn_clear.clicked.connect(self.clear_filters)
        header.add_action(btn_clear)

        self.btn_search = QPushButton("Search")
        self.btn_search.setObjectName("PrimaryButton")
        self.btn_search.setIcon(get_icon("search", "#FFFFFF", size=15))
        self.btn_search.clicked.connect(self.trigger_search)
        header.add_action(self.btn_search)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        panel = GlassCard()
        grid = QGridLayout(panel)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        grid.addWidget(QLabel("Filename"), 0, 0)
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText("Case-insensitive name or *.ext pattern...")
        self.query_edit.setClearButtonEnabled(True)
        self.query_edit.returnPressed.connect(self.trigger_search)
        grid.addWidget(self.query_edit, 0, 1, 1, 2)

        self.chk_wildcard = QCheckBox("Wildcard (*, ?)")
        grid.addWidget(self.chk_wildcard, 0, 3)

        grid.addWidget(QLabel("Extensions"), 1, 0)
        self.ext_edit = QLineEdit()
        self.ext_edit.setPlaceholderText("e.g. pdf, docx, png")
        self.ext_edit.returnPressed.connect(self.trigger_search)
        grid.addWidget(self.ext_edit, 1, 1)

        grid.addWidget(QLabel("Category"), 1, 2)
        self.cat_combo = QComboBox()
        self.cat_combo.addItems(["All", *CATEGORIES])
        grid.addWidget(self.cat_combo, 1, 3)

        # Size bounds
        size_row_min = QHBoxLayout()
        self.chk_min_size = QCheckBox("Min size")
        self.min_size_val = QDoubleSpinBox()
        self.min_size_val.setRange(0, 999999)
        self.min_size_val.setDecimals(1)
        self.min_size_val.setEnabled(False)
        self.min_size_unit = QComboBox()
        self.min_size_unit.addItems(["B", "KB", "MB", "GB"])
        self.min_size_unit.setCurrentText("KB")
        self.min_size_unit.setEnabled(False)
        self.chk_min_size.toggled.connect(self.min_size_val.setEnabled)
        self.chk_min_size.toggled.connect(self.min_size_unit.setEnabled)
        size_row_min.addWidget(self.chk_min_size)
        size_row_min.addWidget(self.min_size_val, 1)
        size_row_min.addWidget(self.min_size_unit)
        grid.addLayout(size_row_min, 2, 0, 1, 2)

        size_row_max = QHBoxLayout()
        self.chk_max_size = QCheckBox("Max size")
        self.max_size_val = QDoubleSpinBox()
        self.max_size_val.setRange(0, 999999)
        self.max_size_val.setDecimals(1)
        self.max_size_val.setValue(100)
        self.max_size_val.setEnabled(False)
        self.max_size_unit = QComboBox()
        self.max_size_unit.addItems(["B", "KB", "MB", "GB"])
        self.max_size_unit.setCurrentText("MB")
        self.max_size_unit.setEnabled(False)
        self.chk_max_size.toggled.connect(self.max_size_val.setEnabled)
        self.chk_max_size.toggled.connect(self.max_size_unit.setEnabled)
        size_row_max.addWidget(self.chk_max_size)
        size_row_max.addWidget(self.max_size_val, 1)
        size_row_max.addWidget(self.max_size_unit)
        grid.addLayout(size_row_max, 2, 2, 1, 2)

        # Date bounds
        date_from_row = QHBoxLayout()
        self.chk_after = QCheckBox("Modified after")
        self.date_after = QDateEdit(QDate.currentDate().addMonths(-1))
        self.date_after.setCalendarPopup(True)
        self.date_after.setEnabled(False)
        self.chk_after.toggled.connect(self.date_after.setEnabled)
        date_from_row.addWidget(self.chk_after)
        date_from_row.addWidget(self.date_after, 1)
        grid.addLayout(date_from_row, 3, 0, 1, 2)

        date_to_row = QHBoxLayout()
        self.chk_before = QCheckBox("Modified before")
        self.date_before = QDateEdit(QDate.currentDate())
        self.date_before.setCalendarPopup(True)
        self.date_before.setEnabled(False)
        self.chk_before.toggled.connect(self.date_before.setEnabled)
        date_to_row.addWidget(self.chk_before)
        date_to_row.addWidget(self.date_before, 1)
        grid.addLayout(date_to_row, 3, 2, 1, 2)

        layout.addWidget(panel)

        self.empty_state = EmptyStateWidget(
            "search",
            "Run a local background search",
            "Combine filename, extension, category, size, and date filters. Search runs off the UI thread so the window stays responsive.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        layout.addWidget(self.empty_state, 1)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Category", "Size", "Modified", "Path"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        self.table.setColumnWidth(0, 240)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 140)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setVisible(False)
        layout.addWidget(self.table, 1)

        self.footer_lbl = QLabel("")
        self.footer_lbl.setObjectName("MutedLabel")
        layout.addWidget(self.footer_lbl)

    def set_root(self, root_path: str) -> None:
        self._root = root_path
        self.btn_search.setEnabled(bool(root_path))
        self.empty_state.action_btn.setVisible(not bool(root_path))

    def apply_quick_query(self, text: str = "", category: str = "") -> None:
        if text:
            self.query_edit.setText(text)
        if category:
            self.cat_combo.setCurrentText(category)
        if self._root:
            self.trigger_search()

    def clear_filters(self) -> None:
        self.query_edit.clear()
        self.ext_edit.clear()
        self.chk_wildcard.setChecked(False)
        self.cat_combo.setCurrentIndex(0)
        self.chk_min_size.setChecked(False)
        self.chk_max_size.setChecked(False)
        self.chk_after.setChecked(False)
        self.chk_before.setChecked(False)
        self.banner.clear()

    def build_query(self) -> SearchQuery:
        min_bytes = (
            parse_size_input(self.min_size_val.value(), self.min_size_unit.currentText())
            if self.chk_min_size.isChecked()
            else None
        )
        max_bytes = (
            parse_size_input(self.max_size_val.value(), self.max_size_unit.currentText())
            if self.chk_max_size.isChecked()
            else None
        )
        mod_after = None
        if self.chk_after.isChecked():
            d = self.date_after.date()
            mod_after = datetime.combine(datetime(d.year(), d.month(), d.day()).date(), time.min).timestamp()
        mod_before = None
        if self.chk_before.isChecked():
            d = self.date_before.date()
            mod_before = datetime.combine(datetime(d.year(), d.month(), d.day()).date(), time.max).timestamp()

        return SearchQuery(
            text=self.query_edit.text().strip(),
            use_wildcard=self.chk_wildcard.isChecked(),
            extensions=parse_extensions(self.ext_edit.text()),
            category="" if self.cat_combo.currentText() == "All" else self.cat_combo.currentText(),
            min_size=min_bytes,
            max_size=max_bytes,
            modified_after=mod_after,
            modified_before=mod_before,
        )

    def trigger_search(self) -> None:
        if not self._root:
            self.choose_root_requested.emit()
            return
        self.search_requested.emit(self._root, self.build_query())

    def display_results(self, matches: list[FileEntry], errors: list[str], cancelled: bool) -> None:
        if cancelled:
            self.banner.show_message("Search cancelled.", "warning")
        elif errors:
            self.banner.show_message(f"{len(errors)} unreadable item(s) skipped during search.", "warning")
        else:
            self.banner.clear()

        if not matches:
            self.table.setVisible(False)
            self.empty_state.setVisible(True)
            self.empty_state.set_content("No matching files", "Try broadening your query or adjusting size/date filters.")
            self.footer_lbl.setText("0 matches")
            return

        self.empty_state.setVisible(False)
        self.table.setVisible(True)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(matches))

        for r_idx, fe in enumerate(matches):
            name_it = SortableItem(fe.name, fe.name.lower())
            name_it.setIcon(get_category_icon(fe.category, 16))
            name_it.setData(Qt.ItemDataRole.UserRole + 2, fe.path)
            self.table.setItem(r_idx, 0, name_it)
            self.table.setItem(r_idx, 1, SortableItem(fe.category, fe.category.lower()))
            sz_it = SortableItem(format_bytes(fe.size), fe.size)
            sz_it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(r_idx, 2, sz_it)
            self.table.setItem(r_idx, 3, SortableItem(format_date_short(fe.modified_ts), fe.modified_ts))
            path_it = SortableItem(fe.path, fe.path.lower())
            path_it.setToolTip(fe.path)
            self.table.setItem(r_idx, 4, path_it)

        self.table.setSortingEnabled(True)
        total_bytes = sum(f.size for f in matches)
        self.footer_lbl.setText(f"Found {len(matches):,} file(s)  ·  Total matched size: {format_bytes(total_bytes)}")

    def _row_path(self, row: int) -> Path | None:
        item = self.table.item(row, 0)
        if not item:
            return None
        raw = item.data(Qt.ItemDataRole.UserRole + 2)
        return Path(raw) if raw else None

    def _on_double_click(self, row: int, _col: int) -> None:
        p = self._row_path(row)
        if p:
            open_file_native(p)

    def _show_context_menu(self, pos) -> None:
        p = self._row_path(self.table.currentRow())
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
