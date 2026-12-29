"""File Explorer page: strictly root-scoped browsing, sorting, search, filtering, native actions."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction, QColor, QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import CATEGORIES
from filemind.core.scanner import list_directory_children
from filemind.models.file_models import FileEntry
from filemind.services.app_service import AppService
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    SortableItem,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes, format_date_short
from filemind.utils.icons import get_category_icon, get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer
from filemind.utils.safety import is_within_root


class ExplorerPage(QWidget):
    choose_root_requested = Signal()
    inspect_requested = Signal(str)

    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._root: Path | None = None
        self._current_dir: Path | None = None
        self._all_entries: list[FileEntry] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "File Explorer",
            "Browse files strictly inside the selected root directory.",
        )
        self.btn_open = QPushButton("Open")
        self.btn_open.setIcon(get_icon("external", "#E8EEF7", size=14))
        self.btn_open.clicked.connect(self._open_selected)
        header.add_action(self.btn_open)

        self.btn_reveal = QPushButton("Reveal Folder")
        self.btn_reveal.setIcon(get_icon("folder_open", "#22D3EE", size=14))
        self.btn_reveal.clicked.connect(self._reveal_selected)
        header.add_action(self.btn_reveal)

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setIcon(get_icon("refresh", "#E8EEF7", size=14))
        self.btn_refresh.clicked.connect(self.refresh)
        header.add_action(self.btn_refresh)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        # Toolbar card
        bar = GlassCard()
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(12, 8, 12, 8)
        bar_lay.setSpacing(8)

        self.btn_up = QPushButton("Up")
        self.btn_up.setIcon(get_icon("arrow_up", "#CBD5E1", size=14))
        self.btn_up.setEnabled(False)
        self.btn_up.clicked.connect(self._go_up)
        bar_lay.addWidget(self.btn_up)

        self.path_lbl = QLabel("No root selected")
        self.path_lbl.setObjectName("MonoLabel")
        self.path_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        bar_lay.addWidget(self.path_lbl, 1)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter current folder...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFixedWidth(210)
        self.search_edit.textChanged.connect(self._apply_filters)
        bar_lay.addWidget(self.search_edit)

        self.cat_combo = QComboBox()
        self.cat_combo.addItems(["All", "Folder", *CATEGORIES])
        self.cat_combo.setMinimumWidth(125)
        self.cat_combo.currentTextChanged.connect(self._apply_filters)
        bar_lay.addWidget(self.cat_combo)
        layout.addWidget(bar)

        self.empty_state = EmptyStateWidget(
            "folder",
            "No root folder selected",
            "Select a folder from the top bar to browse its contents safely inside that boundary.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        layout.addWidget(self.empty_state, 1)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Type", "Extension", "Size", "Modified"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        self.table.setIconSize(QSize(16, 16))
        self.table.setColumnWidth(0, 380)
        self.table.setColumnWidth(1, 115)
        self.table.setColumnWidth(2, 95)
        self.table.setColumnWidth(3, 115)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setVisible(False)
        layout.addWidget(self.table, 1)

        self.footer_lbl = QLabel("")
        self.footer_lbl.setObjectName("MutedLabel")
        layout.addWidget(self.footer_lbl)

    def set_root(self, root_path: str) -> None:
        if not root_path:
            self._root = None
            self._current_dir = None
            self.table.setVisible(False)
            self.empty_state.setVisible(True)
            self.path_lbl.setText("No root selected")
            self.btn_up.setEnabled(False)
            self.footer_lbl.setText("")
            return
        self._root = Path(root_path).resolve()
        self._navigate_to(self._root)

    def _navigate_to(self, target: Path) -> None:
        if not self._root:
            return
        resolved = target.resolve(strict=False)
        if not is_within_root(resolved, self._root):
            self.banner.show_message("Navigation outside the selected root folder is blocked.", "warning")
            return
        self._current_dir = resolved
        self.refresh()

    def refresh(self) -> None:
        if not self._current_dir or not self._root:
            return
        include_hidden = bool(self._service.get_setting("include_hidden", True))
        self._all_entries, errors = list_directory_children(
            self._current_dir,
            include_hidden=include_hidden,
        )
        if errors:
            self.banner.show_message(f"{len(errors)} item(s) could not be read: {errors[0]}", "warning")
        else:
            self.banner.clear()

        try:
            rel = self._current_dir.relative_to(self._root)
            rel_str = "\\" if str(rel) == "." else f"\\{rel}"
        except ValueError:
            rel_str = str(self._current_dir)
        self.path_lbl.setText(f"{self._root.name}{rel_str}")
        self.path_lbl.setToolTip(str(self._current_dir))
        self.btn_up.setEnabled(self._current_dir != self._root)

        self.empty_state.setVisible(False)
        self.table.setVisible(True)
        self._apply_filters()

    def _apply_filters(self) -> None:
        query = self.search_edit.text().strip().lower()
        cat = self.cat_combo.currentText()
        filtered = [
            e
            for e in self._all_entries
            if (not query or query in e.name.lower())
            and (cat == "All" or e.category == cat)
        ]

        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(filtered))
        total_size = 0
        for row_idx, entry in enumerate(filtered):
            name_item = SortableItem(entry.name, (0 if entry.is_dir else 1, entry.name.lower()))
            name_item.setIcon(get_category_icon(entry.category, 16))
            name_item.setData(Qt.ItemDataRole.UserRole + 2, entry.path)
            name_item.setData(Qt.ItemDataRole.UserRole + 3, entry.is_dir)
            if entry.is_hidden:
                name_item.setForeground(QColor("#94A3B8"))
            self.table.setItem(row_idx, 0, name_item)

            self.table.setItem(row_idx, 1, SortableItem(entry.category, entry.category.lower()))
            self.table.setItem(
                row_idx,
                2,
                SortableItem(entry.extension or "—", entry.extension.lower()),
            )
            size_txt = "—" if entry.is_dir else format_bytes(entry.size)
            size_item = SortableItem(size_txt, -1 if entry.is_dir else entry.size)
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 3, size_item)

            mod_item = SortableItem(format_date_short(entry.modified_ts), entry.modified_ts)
            self.table.setItem(row_idx, 4, mod_item)
            total_size += entry.size

        self.table.setSortingEnabled(True)
        self.footer_lbl.setText(
            f"{len(filtered):,} item(s) shown  ·  {format_bytes(total_size)} in visible files  ·  Root: {self._root}"
        )

    def _go_up(self) -> None:
        if not self._root or not self._current_dir or self._current_dir == self._root:
            return
        parent = self._current_dir.parent
        if is_within_root(parent, self._root):
            self._navigate_to(parent)

    def _selected_path(self) -> tuple[Path | None, bool]:
        row = self.table.currentRow()
        if row < 0:
            return None, False
        item = self.table.item(row, 0)
        if not item:
            return None, False
        raw = item.data(Qt.ItemDataRole.UserRole + 2)
        is_dir = bool(item.data(Qt.ItemDataRole.UserRole + 3))
        return (Path(raw), is_dir) if raw else (None, False)

    def _on_double_click(self, row: int, _col: int) -> None:
        item = self.table.item(row, 0)
        if not item:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole + 2))
        is_dir = bool(item.data(Qt.ItemDataRole.UserRole + 3))
        if is_dir:
            self._navigate_to(path)
        else:
            self._open_path(path)

    def _open_selected(self) -> None:
        path, is_dir = self._selected_path()
        if not path:
            return
        if is_dir:
            self._navigate_to(path)
        else:
            self._open_path(path)

    def _open_path(self, path: Path) -> None:
        try:
            open_file_native(path)
        except OSError as exc:
            QMessageBox.warning(self, "Cannot Open File", str(exc))

    def _reveal_selected(self) -> None:
        path, _ = self._selected_path()
        target = path or self._current_dir
        if not target:
            return
        try:
            reveal_in_explorer(target)
        except OSError as exc:
            QMessageBox.warning(self, "Cannot Open Folder", str(exc))

    def _show_context_menu(self, pos) -> None:
        path, is_dir = self._selected_path()
        if not path:
            return
        menu = QMenu(self)
        act_open = QAction("Open Folder" if is_dir else "Open File", self)
        act_open.triggered.connect(self._open_selected)
        menu.addAction(act_open)

        act_reveal = QAction("Open Containing Folder", self)
        act_reveal.triggered.connect(self._reveal_selected)
        menu.addAction(act_reveal)

        act_inspect = QAction("Inspect in File Insights", self)
        act_inspect.triggered.connect(lambda: self.inspect_requested.emit(str(path)))
        menu.addAction(act_inspect)

        menu.addSeparator()
        act_copy = QAction("Copy Full Path", self)
        act_copy.triggered.connect(lambda: QGuiApplication.clipboard().setText(str(path)))
        menu.addAction(act_copy)
        menu.exec(self.table.viewport().mapToGlobal(pos))
