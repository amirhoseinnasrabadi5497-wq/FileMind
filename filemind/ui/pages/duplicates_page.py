"""Duplicate Finder page: exact SHA-256 groups, reclaimable space, safe Recycle Bin action."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction, QColor, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from filemind.models.file_models import DuplicateScanResult
from filemind.services.app_service import AppService
from filemind.ui.components.dialogs import show_confirm_dialog
from filemind.ui.components.stat_card import StatCard
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes, format_date_short
from filemind.utils.icons import get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer, send_to_recycle_bin


class DuplicatesPage(QWidget):
    choose_root_requested = Signal()
    scan_duplicates_requested = Signal(str, int)  # root, min_size_bytes
    inspect_requested = Signal(str)
    files_recycled = Signal(int, int)             # count, bytes_freed

    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._root = ""
        self._last_result: DuplicateScanResult | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "Duplicate Finder",
            "Size grouping + partial check + full streaming SHA-256 verification.",
        )
        self.btn_scan = QPushButton("Find Duplicates")
        self.btn_scan.setObjectName("PrimaryButton")
        self.btn_scan.setIcon(get_icon("duplicates", "#FFFFFF", size=15))
        self.btn_scan.setIconSize(QSize(15, 15))
        self.btn_scan.clicked.connect(self._on_scan_clicked)
        header.add_action(self.btn_scan)

        self.btn_recycle = QPushButton("Move Selected to Recycle Bin")
        self.btn_recycle.setObjectName("DangerButton")
        self.btn_recycle.setIcon(get_icon("trash", "#FDA4AF", size=14))
        self.btn_recycle.setEnabled(False)
        self.btn_recycle.clicked.connect(self._on_recycle_clicked)
        header.add_action(self.btn_recycle)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.card_groups = StatCard("Duplicate Groups", "—", "Exact SHA-256 matches", "duplicates", "#2F81F7")
        self.card_copies = StatCard("Redundant Copies", "—", "Extra copies detected", "copy", "#22D3EE")
        self.card_reclaim = StatCard("Reclaimable Space", "—", "If extra copies are removed", "bars", "#F59E0B")
        kpi_row.addWidget(self.card_groups)
        kpi_row.addWidget(self.card_copies)
        kpi_row.addWidget(self.card_reclaim)
        layout.addLayout(kpi_row)

        toolbar = GlassCard()
        tb_lay = QHBoxLayout(toolbar)
        tb_lay.setContentsMargins(12, 8, 12, 8)
        tb_lay.setSpacing(10)

        self.chk_include_empty = QCheckBox("Include 0-byte files")
        tb_lay.addWidget(self.chk_include_empty)
        tb_lay.addStretch(1)

        btn_keep_old = QPushButton("Select Redundant (Keep Oldest)")
        btn_keep_old.setObjectName("GhostButton")
        btn_keep_old.clicked.connect(lambda: self._smart_select("oldest"))
        tb_lay.addWidget(btn_keep_old)

        btn_keep_new = QPushButton("Select Redundant (Keep Newest)")
        btn_keep_new.setObjectName("GhostButton")
        btn_keep_new.clicked.connect(lambda: self._smart_select("newest"))
        tb_lay.addWidget(btn_keep_new)

        btn_clear = QPushButton("Clear Selection")
        btn_clear.setObjectName("GhostButton")
        btn_clear.clicked.connect(lambda: self._smart_select("none"))
        tb_lay.addWidget(btn_clear)
        layout.addWidget(toolbar)

        self.empty_state = EmptyStateWidget(
            "duplicates",
            "Ready to scan for duplicates",
            "FileMind verifies every duplicate group with full streaming SHA-256 hashes. "
            "No file is ever deleted automatically.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        layout.addWidget(self.empty_state, 1)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["File / Group", "Full Path", "Size", "Modified", "SHA-256"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setWordWrap(False)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.setColumnWidth(0, 220)
        self.tree.setColumnWidth(1, 390)
        self.tree.setColumnWidth(2, 95)
        self.tree.setColumnWidth(3, 138)
        self.tree.setVisible(False)
        layout.addWidget(self.tree, 1)

        self.footer_lbl = QLabel("")
        self.footer_lbl.setObjectName("MutedLabel")
        layout.addWidget(self.footer_lbl)

    def set_root(self, root_path: str) -> None:
        self._root = root_path
        self.btn_scan.setEnabled(bool(root_path))
        self.empty_state.action_btn.setVisible(not bool(root_path))
        if root_path and not self._last_result:
            self.empty_state.set_content(
                "Click Find Duplicates",
                f"Analyze exact duplicate content inside:\n{root_path}",
            )

    def _on_scan_clicked(self) -> None:
        if not self._root:
            self.choose_root_requested.emit()
            return
        min_bytes = 0 if self.chk_include_empty.isChecked() else int(
            self._service.get_setting("min_duplicate_size_bytes", 1)
        )
        self.scan_duplicates_requested.emit(self._root, max(0, min_bytes))

    def display_result(self, result: DuplicateScanResult) -> None:
        self._last_result = result
        self.card_groups.set_data(f"{len(result.groups):,}", f"{result.files_hashed:,} files SHA-256 hashed")
        self.card_copies.set_data(f"{result.duplicate_copies:,}", f"Out of {result.total_files_scanned:,} scanned")
        self.card_reclaim.set_data(
            format_bytes(result.reclaimable_bytes),
            f"Completed in {result.duration_seconds:.2f}s",
        )

        if result.cancelled:
            self.banner.show_message("Duplicate scan was cancelled before finishing.", "warning")
        elif result.errors:
            self.banner.show_message(
                f"Completed with {len(result.errors)} unreadable file(s).", "warning"
            )
        else:
            self.banner.clear()

        self.tree.blockSignals(True)
        self.tree.clear()

        if not result.groups:
            self.tree.setVisible(False)
            self.empty_state.setVisible(True)
            self.empty_state.set_content(
                "No duplicate files found",
                f"Checked {result.total_files_scanned:,} files ({result.size_candidates:,} same-size candidates) "
                f"in {result.duration_seconds:.2f}s.",
            )
            self.tree.blockSignals(False)
            self._update_selected_summary()
            return

        self.empty_state.setVisible(False)
        self.tree.setVisible(True)

        for g_idx, grp in enumerate(result.groups, start=1):
            header = QTreeWidgetItem(self.tree)
            header.setFirstColumnSpanned(True)
            header.setText(
                0,
                f"Group #{g_idx}   ·   {grp.count} identical copies   ·   "
                f"{format_bytes(grp.file_size)} each   ·   Reclaimable: {format_bytes(grp.reclaimable_bytes)}   ·   "
                f"SHA-256: {grp.sha256[:16]}...",
            )
            header.setToolTip(0, f"Full SHA-256: {grp.sha256}")
            header.setForeground(0, QColor("#22D3EE"))
            header.setBackground(0, QColor(34, 211, 238, 22))
            font = header.font(0)
            font.setBold(True)
            header.setFont(0, font)
            header.setData(0, Qt.ItemDataRole.UserRole, grp.sha256)
            header.setExpanded(True)

            for fe in grp.files:
                child = QTreeWidgetItem(header)
                child.setFlags(
                    child.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable
                )
                child.setCheckState(0, Qt.CheckState.Unchecked)
                child.setText(0, fe.name)
                child.setText(1, fe.path)
                child.setToolTip(1, fe.path)
                child.setText(2, format_bytes(fe.size))
                child.setText(3, format_date_short(fe.modified_ts))
                child.setText(4, grp.sha256[:16])
                child.setToolTip(4, grp.sha256)
                child.setData(0, Qt.ItemDataRole.UserRole + 1, fe.path)
                child.setData(0, Qt.ItemDataRole.UserRole + 2, fe.size)
                child.setData(0, Qt.ItemDataRole.UserRole + 3, fe.modified_ts)
                child.setData(0, Qt.ItemDataRole.UserRole + 4, grp.sha256)

        self.tree.blockSignals(False)
        self._update_selected_summary()

    def _smart_select(self, mode: str) -> None:
        self.tree.blockSignals(True)
        for g_idx in range(self.tree.topLevelItemCount()):
            grp_item = self.tree.topLevelItem(g_idx)
            count = grp_item.childCount()
            if count == 0:
                continue
            children = [grp_item.child(i) for i in range(count)]
            if mode == "none":
                for ch in children:
                    ch.setCheckState(0, Qt.CheckState.Unchecked)
                continue

            if mode == "oldest":
                keep = min(children, key=lambda c: float(c.data(0, Qt.ItemDataRole.UserRole + 3) or 0.0))
            else:
                keep = max(children, key=lambda c: float(c.data(0, Qt.ItemDataRole.UserRole + 3) or 0.0))
            for ch in children:
                ch.setCheckState(0, Qt.CheckState.Unchecked if ch is keep else Qt.CheckState.Checked)
        self.tree.blockSignals(False)
        self._update_selected_summary()

    def _on_item_changed(self, _item: QTreeWidgetItem, col: int) -> None:
        if col == 0:
            self._update_selected_summary()

    def _checked_items(self) -> tuple[list[tuple[Path, int]], list[str]]:
        checked: list[tuple[Path, int]] = []
        fully_selected_groups: list[str] = []
        for g_idx in range(self.tree.topLevelItemCount()):
            grp = self.tree.topLevelItem(g_idx)
            g_checked = 0
            for c_idx in range(grp.childCount()):
                ch = grp.child(c_idx)
                if ch.checkState(0) == Qt.CheckState.Checked:
                    p = ch.data(0, Qt.ItemDataRole.UserRole + 1)
                    sz = int(ch.data(0, Qt.ItemDataRole.UserRole + 2) or 0)
                    checked.append((Path(p), sz))
                    g_checked += 1
            if grp.childCount() > 0 and g_checked == grp.childCount():
                fully_selected_groups.append(grp.text(0))
        return checked, fully_selected_groups

    def _update_selected_summary(self) -> None:
        checked, full_groups = self._checked_items()
        total_bytes = sum(sz for _, sz in checked)
        self.btn_recycle.setEnabled(len(checked) > 0)
        msg = f"{len(checked):,} copy(ies) selected ({format_bytes(total_bytes)})"
        if full_groups:
            msg += f"  ·  Warning: all copies checked in {len(full_groups)} group(s)"
        self.footer_lbl.setText(msg)

    def _on_recycle_clicked(self) -> None:
        checked, full_groups = self._checked_items()
        if not checked:
            return
        total_bytes = sum(sz for _, sz in checked)
        warning = ""
        if full_groups:
            warning = (
                f"\n\nWARNING: Every copy is selected in {len(full_groups)} group(s):\n"
                + "\n".join(f"  - {g}" for g in full_groups[:5])
                + "\nUncheck at least one file per group if you want to keep a copy."
            )
        details = "\n".join(str(p) for p, _ in checked[:40])
        if len(checked) > 40:
            details += f"\n... and {len(checked) - 40} more file(s)."

        ok = show_confirm_dialog(
            self,
            "Move Selected Duplicates to Recycle Bin",
            f"Send {len(checked):,} selected file(s) ({format_bytes(total_bytes)}) to the Windows Recycle Bin? "
            "Files can be restored from the Recycle Bin. FileMind never permanently deletes files." + warning,
            details,
            confirm_text="Move to Recycle Bin",
            danger=True,
        )
        if not ok:
            return

        paths = [p for p, _ in checked]
        success, msg = send_to_recycle_bin(paths)
        if not success:
            self._service.activity.log(
                "RECYCLE_DUPLICATES",
                "FAILED",
                msg,
                root_path=self._root,
                details={"attempted_count": len(paths), "error": msg},
            )
            QMessageBox.warning(self, "Recycle Bin Error", msg)
            return

        self._service.activity.log(
            "RECYCLE_DUPLICATES",
            "SUCCESS",
            f"Moved {len(paths):,} duplicate copy(ies) ({format_bytes(total_bytes)}) to Recycle Bin",
            root_path=self._root,
            details={"files": [str(p) for p in paths], "bytes": total_bytes},
        )
        self._service.invalidate_scan_cache(self._root)
        self.banner.show_message(msg, "success")
        self.files_recycled.emit(len(paths), total_bytes)
        # Re-run duplicate detection to reflect live filesystem state
        self._on_scan_clicked()

    def _show_context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        if not item:
            return
        file_path = item.data(0, Qt.ItemDataRole.UserRole + 1)
        full_hash = item.data(0, Qt.ItemDataRole.UserRole + 4) or item.data(0, Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        if file_path:
            p = Path(file_path)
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
        if full_hash:
            a_hash = QAction("Copy SHA-256 Hash", self)
            a_hash.triggered.connect(lambda: QGuiApplication.clipboard().setText(str(full_hash)))
            menu.addAction(a_hash)
        if not menu.isEmpty():
            menu.exec(self.tree.viewport().mapToGlobal(pos))
