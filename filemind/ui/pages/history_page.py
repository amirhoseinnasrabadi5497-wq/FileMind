"""Activity History page backed by SQLite with filters, detail inspector, CSV export, and clear."""

from __future__ import annotations

import csv

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from filemind.models.file_models import ActivityRecord
from filemind.services.app_service import AppService
from filemind.ui.components.dialogs import show_confirm_dialog
from filemind.ui.components.widgets import GlassCard, SectionHeader, StatusBanner
from filemind.utils.icons import get_icon


class HistoryPage(QWidget):
    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._records: list[ActivityRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "Activity History",
            "Persistent SQLite audit log of scans, organizations, undos, duplicate actions, and errors.",
        )
        btn_export = QPushButton("Export CSV")
        btn_export.setIcon(get_icon("download", "#CBD5E1", size=14))
        btn_export.clicked.connect(self._export_csv)
        header.add_action(btn_export)

        btn_clear = QPushButton("Clear History")
        btn_clear.setObjectName("DangerButton")
        btn_clear.setIcon(get_icon("trash", "#FDA4AF", size=14))
        btn_clear.clicked.connect(self._clear_history)
        header.add_action(btn_clear)

        btn_refresh = QPushButton("Refresh")
        btn_refresh.setIcon(get_icon("refresh", "#E8EEF7", size=14))
        btn_refresh.clicked.connect(self.refresh)
        header.add_action(btn_refresh)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        bar = GlassCard()
        b_lay = QHBoxLayout(bar)
        b_lay.setContentsMargins(12, 8, 12, 8)
        b_lay.setSpacing(10)

        self.action_combo = QComboBox()
        self.action_combo.addItem("All")
        self.action_combo.currentTextChanged.connect(self.refresh)
        self.action_combo.setMinimumWidth(145)
        b_lay.addWidget(self.action_combo)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["All", "SUCCESS", "WARNING", "FAILED", "CANCELLED", "INFO"])
        self.status_combo.currentTextChanged.connect(self.refresh)
        self.status_combo.setMinimumWidth(120)
        b_lay.addWidget(self.status_combo)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search summary, path, or JSON details...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh)
        b_lay.addWidget(self.search_edit, 1)
        layout.addWidget(bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Timestamp", "Action", "Status", "Root Folder", "Summary"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0, 150)
        self.table.setColumnWidth(1, 130)
        self.table.setColumnWidth(2, 95)
        self.table.setColumnWidth(3, 240)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.table)

        self.detail_box = QPlainTextEdit()
        self.detail_box.setReadOnly(True)
        self.detail_box.setPlaceholderText("Select an entry above to inspect full structured details.")
        self.detail_box.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;"
        )
        splitter.addWidget(self.detail_box)
        splitter.setSizes([380, 130])
        layout.addWidget(splitter, 1)

        self.refresh()

    def refresh(self) -> None:
        current_action = self.action_combo.currentText()
        actions = ["All", *self._service.activity.distinct_actions()]
        self.action_combo.blockSignals(True)
        self.action_combo.clear()
        self.action_combo.addItems(actions)
        if current_action in actions:
            self.action_combo.setCurrentText(current_action)
        self.action_combo.blockSignals(False)

        self._records = self._service.activity.list_records(
            limit=400,
            action_filter=self.action_combo.currentText(),
            status_filter=self.status_combo.currentText(),
            search_text=self.search_edit.text(),
        )
        self.table.setRowCount(len(self._records))
        for r_idx, rec in enumerate(self._records):
            self.table.setItem(r_idx, 0, QTableWidgetItem(rec.timestamp))
            self.table.setItem(r_idx, 1, QTableWidgetItem(rec.action))
            st_item = QTableWidgetItem(rec.status)
            color = {
                "SUCCESS": "#34D399",
                "WARNING": "#FBBF24",
                "FAILED": "#FB7185",
                "CANCELLED": "#94A3B8",
            }.get(rec.status, "#38BDF8")
            st_item.setForeground(QColor(color))
            self.table.setItem(r_idx, 2, st_item)
            root_it = QTableWidgetItem(rec.root_path or "—")
            if rec.root_path:
                root_it.setToolTip(rec.root_path)
            self.table.setItem(r_idx, 3, root_it)
            self.table.setItem(r_idx, 4, QTableWidgetItem(rec.summary))

        if not self._records:
            self.detail_box.clear()

    def _on_selection_changed(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self._records):
            rec = self._records[row]
            text = (
                f"ID: {rec.id}   |   Action: {rec.action}   |   Status: {rec.status}\n"
                f"Root: {rec.root_path or '—'}\n"
                f"Summary: {rec.summary}\n\n"
                f"Details:\n{rec.details_json}"
            )
            self.detail_box.setPlainText(text)

    def _clear_history(self) -> None:
        need_confirm = bool(self._service.get_setting("confirm_clear_history", True))
        if need_confirm:
            ok = show_confirm_dialog(
                self,
                "Clear Activity History",
                "Remove all entries from the local SQLite activity log? Your files will not be affected.",
                confirm_text="Clear History",
                danger=True,
            )
            if not ok:
                return
        deleted = self._service.activity.clear_all()
        self.banner.show_message(f"Cleared {deleted:,} history record(s).", "info")
        self.refresh()

    def _export_csv(self) -> None:
        if not self._records:
            self.banner.show_message("No records to export.", "info")
            return
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Activity History",
            str(self._service.paths.data_dir / "filemind-activity-history.csv"),
            "CSV Files (*.csv)",
        )
        if not out_path:
            return
        try:
            with open(out_path, "w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.writer(fh)
                writer.writerow(["ID", "Timestamp", "Action", "Status", "Root", "Summary", "Details JSON"])
                for r in self._records:
                    writer.writerow([r.id, r.timestamp, r.action, r.status, r.root_path, r.summary, r.details_json])
            self.banner.show_message(f"Exported {len(self._records):,} record(s) to {out_path}", "success")
        except OSError as exc:
            QMessageBox.warning(self, "Export Failed", str(exc))
