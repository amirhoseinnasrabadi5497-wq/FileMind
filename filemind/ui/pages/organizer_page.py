"""Smart Organizer page: preview, collision detection, confirmation, execute, and undo."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import CATEGORY_COLORS
from filemind.models.file_models import OrganizationBatchResult, OrganizationPlanItem
from filemind.services.app_service import AppService
from filemind.ui.components.dialogs import show_confirm_dialog
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    SortableItem,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes
from filemind.utils.icons import get_icon
from filemind.utils.safety import is_protected_system_path


class OrganizerPage(QWidget):
    choose_root_requested = Signal()
    preview_requested = Signal(str, bool, bool)  # root, recursive, include_hidden
    execute_requested = Signal(str, object)       # root, list[OrganizationPlanItem]
    undo_requested = Signal(int, str)             # batch_id, root

    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._root: str = ""
        self._plan: list[OrganizationPlanItem] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "Smart Organizer",
            "Preview category moves and collision-safe renames before anything changes.",
        )
        self.btn_undo = QPushButton("Undo Last Batch")
        self.btn_undo.setIcon(get_icon("undo", "#CBD5E1", size=14))
        self.btn_undo.setEnabled(False)
        self.btn_undo.clicked.connect(self._on_undo_clicked)
        header.add_action(self.btn_undo)

        self.btn_preview = QPushButton("Generate Preview")
        self.btn_preview.setObjectName("CyanButton")
        self.btn_preview.setIcon(get_icon("organize", "#22D3EE", size=15))
        self.btn_preview.setIconSize(QSize(15, 15))
        self.btn_preview.clicked.connect(self._on_preview_clicked)
        header.add_action(self.btn_preview)

        self.btn_apply = QPushButton("Organize Selected")
        self.btn_apply.setObjectName("PrimaryButton")
        self.btn_apply.setIcon(get_icon("check", "#FFFFFF", size=15))
        self.btn_apply.setEnabled(False)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        header.add_action(self.btn_apply)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        opts = GlassCard()
        opts_lay = QHBoxLayout(opts)
        opts_lay.setContentsMargins(14, 10, 14, 10)
        opts_lay.setSpacing(16)

        self.chk_recursive = QCheckBox("Include files inside subfolders")
        self.chk_recursive.setToolTip(
            "When enabled, files from nested subfolders are moved into top-level category folders. "
            "Existing category folders are skipped to stay idempotent."
        )
        opts_lay.addWidget(self.chk_recursive)

        self.chk_hidden = QCheckBox("Include dotfiles")
        opts_lay.addWidget(self.chk_hidden)
        opts_lay.addStretch(1)

        btn_sel_all = QPushButton("Select All")
        btn_sel_all.setObjectName("GhostButton")
        btn_sel_all.clicked.connect(lambda: self._set_all_checks(True))
        opts_lay.addWidget(btn_sel_all)

        btn_sel_none = QPushButton("Deselect All")
        btn_sel_none.setObjectName("GhostButton")
        btn_sel_none.clicked.connect(lambda: self._set_all_checks(False))
        opts_lay.addWidget(btn_sel_none)
        layout.addWidget(opts)

        self.summary_lbl = QLabel("Generate a preview to inspect every source and destination path before anything moves.")
        self.summary_lbl.setObjectName("MutedLabel")
        layout.addWidget(self.summary_lbl)

        self.empty_state = EmptyStateWidget(
            "organize",
            "Ready to plan organization",
            "No files are ever moved automatically. Select a folder and click Generate Preview to review "
            "categories and collision-safe destination names.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        layout.addWidget(self.empty_state, 1)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Move", "Category", "Source File", "Planned Destination", "Size", "Status"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0, 56)
        self.table.setColumnWidth(1, 105)
        self.table.setColumnWidth(2, 260)
        self.table.setColumnWidth(3, 300)
        self.table.setColumnWidth(4, 95)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.setVisible(False)
        layout.addWidget(self.table, 1)

    def set_root(self, root_path: str) -> None:
        self._root = root_path
        self._plan = []
        self.table.setRowCount(0)
        self.table.setVisible(False)
        self.btn_apply.setEnabled(False)
        self.empty_state.setVisible(True)
        self.empty_state.action_btn.setVisible(not bool(root_path))

        if not root_path:
            self.banner.clear()
            self.btn_preview.setEnabled(False)
            self.btn_undo.setEnabled(False)
            return

        protected, reason = is_protected_system_path(root_path)
        if protected:
            self.banner.show_message(f"Protected path: {reason} Organization is disabled here.", "error")
            self.btn_preview.setEnabled(False)
        else:
            self.banner.clear()
            self.btn_preview.setEnabled(True)
            self.empty_state.set_content(
                "Click Generate Preview",
                f"Review planned categorization for:\n{root_path}",
            )
        self.refresh_undo_state()

    def refresh_undo_state(self) -> None:
        batch = self._service.organizations.get_latest_undoable_batch(self._root)
        self.btn_undo.setEnabled(batch is not None)
        if batch:
            self.btn_undo.setToolTip(
                f"Restore {batch.moved_count} file(s) from batch #{batch.batch_id} ({batch.timestamp})"
            )
        else:
            self.btn_undo.setToolTip("No undoable organization batch for this folder")

    def _on_preview_clicked(self) -> None:
        if not self._root:
            self.choose_root_requested.emit()
            return
        self.preview_requested.emit(
            self._root,
            self.chk_recursive.isChecked(),
            self.chk_hidden.isChecked(),
        )

    def display_plan(self, plan: list[OrganizationPlanItem], errors: list[str]) -> None:
        self._plan = plan
        if errors:
            self.banner.show_message(f"{len(errors)} warning(s): {errors[0]}", "warning")
        else:
            self.banner.clear()

        if not plan:
            self.table.setVisible(False)
            self.empty_state.setVisible(True)
            self.empty_state.set_content(
                "Nothing to organize",
                "No eligible files were found at this location with the current options.",
            )
            self.btn_apply.setEnabled(False)
            self.summary_lbl.setText("0 files queued.")
            return

        self.empty_state.setVisible(False)
        self.table.setVisible(True)
        self.table.blockSignals(True)
        self.table.setRowCount(len(plan))

        for row_idx, item in enumerate(plan):
            chk = QTableWidgetItem()
            chk.setFlags(
                (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable)
                if not item.already_organized
                else (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            )
            chk.setCheckState(
                Qt.CheckState.Checked if item.selected else Qt.CheckState.Unchecked
            )
            chk.setData(Qt.ItemDataRole.UserRole, row_idx)
            self.table.setItem(row_idx, 0, chk)

            cat_item = QTableWidgetItem(item.category)
            cat_item.setForeground(QColor(CATEGORY_COLORS.get(item.category, "#CBD5E1")))
            self.table.setItem(row_idx, 1, cat_item)

            src_rel = self._rel(item.source_path)
            dst_rel = self._rel(item.destination_path)
            self.table.setItem(row_idx, 2, QTableWidgetItem(src_rel))
            self.table.setItem(row_idx, 3, QTableWidgetItem(dst_rel))

            sz_item = SortableItem(format_bytes(item.size), item.size)
            sz_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 4, sz_item)

            if item.already_organized:
                st = QTableWidgetItem("Already organized")
                st.setForeground(QColor("#64748B"))
            elif item.collision:
                st = QTableWidgetItem("Renamed (collision safe)")
                st.setForeground(QColor("#FBBF24"))
            else:
                st = QTableWidgetItem("Ready")
                st.setForeground(QColor("#34D399"))
            self.table.setItem(row_idx, 5, st)

        self.table.blockSignals(False)
        self._update_summary()

    def _rel(self, full_path: str) -> str:
        if not self._root:
            return full_path
        try:
            return str(Path(full_path).relative_to(self._root))
        except ValueError:
            return full_path

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() != 0:
            return
        idx = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self._plan):
            self._plan[idx].selected = item.checkState() == Qt.CheckState.Checked
            self._update_summary()

    def _set_all_checks(self, checked: bool) -> None:
        self.table.blockSignals(True)
        for row_idx, plan_item in enumerate(self._plan):
            if plan_item.already_organized:
                continue
            plan_item.selected = checked
            it = self.table.item(row_idx, 0)
            if it:
                it.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_summary()

    def _update_summary(self) -> None:
        selected = [p for p in self._plan if p.selected and not p.already_organized]
        collisions = sum(1 for p in selected if p.collision)
        already = sum(1 for p in self._plan if p.already_organized)
        self.btn_apply.setEnabled(len(selected) > 0)
        self.summary_lbl.setText(
            f"{len(selected):,} file(s) selected to move  ·  {collisions:,} collision-safe rename(s)  ·  "
            f"{already:,} already organized"
        )

    def _on_apply_clicked(self) -> None:
        selected = [p for p in self._plan if p.selected and not p.already_organized]
        if not selected or not self._root:
            return

        counts = Counter(p.category for p in selected)
        collisions = sum(1 for p in selected if p.collision)
        lines = [f"  • {cat}: {cnt} file(s)" for cat, cnt in sorted(counts.items())]
        details = "Target root:\n" + self._root + "\n\nCategory breakdown:\n" + "\n".join(lines)
        if collisions:
            details += f"\n\n{collisions} filename collision(s) will be renamed safely (e.g. 'file (1).ext')."

        ok = show_confirm_dialog(
            self,
            "Confirm Smart Organization",
            f"Move {len(selected):,} file(s) into category subfolders? "
            "No files will be overwritten or deleted, and you can undo this batch afterwards.",
            details,
            confirm_text=f"Move {len(selected):,} File(s)",
        )
        if ok:
            self.execute_requested.emit(self._root, list(selected))

    def display_execution_result(self, result: OrganizationBatchResult) -> None:
        if result.failed_count > 0:
            self.banner.show_message(
                f"Moved {result.moved_count:,} file(s), {result.failed_count:,} failed. "
                "See Activity History for per-file errors.",
                "warning",
            )
            sample = "\n".join(result.errors[:12])
            QMessageBox.warning(self, "Organization Completed with Errors", sample)
        elif result.cancelled:
            self.banner.show_message(
                f"Organization cancelled after moving {result.moved_count:,} file(s).",
                "warning",
            )
        else:
            self.banner.show_message(
                f"Successfully organized {result.moved_count:,} file(s) with zero overwrites.",
                "success",
            )
        self._plan = []
        self.table.setRowCount(0)
        self.table.setVisible(False)
        self.empty_state.setVisible(True)
        self.empty_state.set_content(
            "Organization Complete",
            f"Moved {result.moved_count:,} file(s). Click Generate Preview to inspect again or Undo Last Batch to restore.",
        )
        self.btn_apply.setEnabled(False)
        self.refresh_undo_state()

    def _on_undo_clicked(self) -> None:
        batch = self._service.organizations.get_latest_undoable_batch(self._root)
        if not batch:
            return
        ok = show_confirm_dialog(
            self,
            "Undo Organization Batch",
            f"Restore {batch.moved_count:,} file(s) from batch #{batch.batch_id} back to their original paths? "
            "Existing files will never be overwritten.",
            f"Batch timestamp: {batch.timestamp}\nRoot folder: {batch.root_path}",
            confirm_text="Restore Files",
        )
        if ok:
            self.undo_requested.emit(batch.batch_id, batch.root_path)
