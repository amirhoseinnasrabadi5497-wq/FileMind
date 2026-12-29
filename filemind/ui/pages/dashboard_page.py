"""Dashboard page: live scan metrics, drive usage, file-type chart, and recent activity."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import CATEGORY_COLORS
from filemind.models.file_models import DiskStats, ScanResult
from filemind.services.app_service import AppService
from filemind.ui.components.charts import DiskUsageBar, DonutChartWidget, ExtensionBarsWidget
from filemind.ui.components.stat_card import StatCard
from filemind.ui.components.widgets import (
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes, format_number
from filemind.utils.icons import get_icon
from filemind.utils.platform_win import get_available_drives


class DashboardPage(QWidget):
    choose_root_requested = Signal()
    open_root_requested = Signal(str)
    navigate_requested = Signal(str)
    category_selected = Signal(str)

    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._drives: list[DiskStats] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        container = QWidget()
        self._content_layout = QVBoxLayout(container)
        self._content_layout.setContentsMargins(24, 16, 24, 16)
        self._content_layout.setSpacing(12)
        scroll.setWidget(container)

        header = SectionHeader(
            "Dashboard",
            "Overview of your selected local folder, storage capacity, and recent activity.",
        )
        btn_org = QPushButton("Smart Organize")
        btn_org.setIcon(get_icon("organize", "#22D3EE", size=15))
        btn_org.setIconSize(QSize(15, 15))
        btn_org.clicked.connect(lambda: self.navigate_requested.emit("organizer"))
        header.add_action(btn_org)

        btn_dup = QPushButton("Find Duplicates")
        btn_dup.setIcon(get_icon("duplicates", "#38BDF8", size=15))
        btn_dup.setIconSize(QSize(15, 15))
        btn_dup.clicked.connect(lambda: self.navigate_requested.emit("duplicates"))
        header.add_action(btn_dup)
        self._content_layout.addWidget(header)

        self.banner = StatusBanner()
        self._content_layout.addWidget(self.banner)

        # Empty state before any scan
        self.empty_state = EmptyStateWidget(
            "folder_open",
            "Select a folder to inspect locally",
            "FileMind never scans your C: drive automatically. Choose any folder to see real file counts, "
            "storage distribution, duplicates, and organization opportunities.",
            "Choose Folder",
        )
        self.empty_state.action_clicked.connect(self.choose_root_requested.emit)
        self._content_layout.addWidget(self.empty_state)

        # Stat KPI cards (always show disk metrics even before a scan)
        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(12)

        self.card_files = StatCard("Scanned Files", "—", "No scan yet", "file", "#2F81F7")
        self.card_folders = StatCard("Total Folders", "—", "No scan yet", "folder", "#22D3EE")
        self.card_size = StatCard("Scanned Size", "—", "0 bytes", "bars", "#38BDF8")
        self.card_disk = StatCard("Disk Usage", "—", "Loading...", "hard_drive", "#2DD4BF")

        self.kpi_grid.addWidget(self.card_files, 0, 0)
        self.kpi_grid.addWidget(self.card_folders, 0, 1)
        self.kpi_grid.addWidget(self.card_size, 0, 2)
        self.kpi_grid.addWidget(self.card_disk, 0, 3)
        self._content_layout.addLayout(self.kpi_grid)

        # Disk volume bar card
        disk_card = GlassCard()
        disk_lay = QVBoxLayout(disk_card)
        disk_lay.setContentsMargins(18, 14, 18, 14)
        disk_lay.setSpacing(10)

        disk_top = QHBoxLayout()
        disk_title = QLabel("Local Drive Capacity")
        disk_title.setObjectName("CardTitle")
        disk_top.addWidget(disk_title)
        disk_top.addStretch(1)

        self.drive_combo = QComboBox()
        self.drive_combo.setMinimumWidth(120)
        self.drive_combo.currentIndexChanged.connect(self._on_drive_changed)
        disk_top.addWidget(self.drive_combo)
        disk_lay.addLayout(disk_top)

        self.disk_bar = DiskUsageBar()
        disk_lay.addWidget(self.disk_bar)

        self.disk_meta_lbl = QLabel("")
        self.disk_meta_lbl.setObjectName("MutedLabel")
        disk_lay.addWidget(self.disk_meta_lbl)
        self._content_layout.addWidget(disk_card)

        # Charts row
        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)

        donut_card = GlassCard()
        donut_lay = QVBoxLayout(donut_card)
        donut_lay.setContentsMargins(18, 16, 18, 16)
        donut_lay.setSpacing(10)

        d_head = QHBoxLayout()
        d_title = QLabel("File Type Distribution")
        d_title.setObjectName("CardTitle")
        d_hint = QLabel("Click a slice to filter")
        d_hint.setObjectName("MutedLabel")
        d_head.addWidget(d_title)
        d_head.addStretch(1)
        d_head.addWidget(d_hint)
        donut_lay.addLayout(d_head)

        chart_body = QHBoxLayout()
        chart_body.setSpacing(14)
        self.donut = DonutChartWidget()
        self.donut.slice_clicked.connect(self.category_selected.emit)
        chart_body.addWidget(self.donut, 1)

        self.legend_layout = QVBoxLayout()
        self.legend_layout.setSpacing(6)
        self.legend_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        chart_body.addLayout(self.legend_layout, 1)
        donut_lay.addLayout(chart_body)
        charts_row.addWidget(donut_card, 3)

        ext_card = GlassCard()
        ext_lay = QVBoxLayout(ext_card)
        ext_lay.setContentsMargins(18, 16, 18, 16)
        ext_lay.setSpacing(10)
        ext_title = QLabel("Top Extensions by Size")
        ext_title.setObjectName("CardTitle")
        ext_lay.addWidget(ext_title)
        self.ext_bars = ExtensionBarsWidget()
        ext_lay.addWidget(self.ext_bars, 1)
        charts_row.addWidget(ext_card, 2)
        self._content_layout.addLayout(charts_row)

        # Recent activity card
        act_card = GlassCard()
        act_lay = QVBoxLayout(act_card)
        act_lay.setContentsMargins(18, 14, 18, 14)
        act_lay.setSpacing(10)

        act_head = QHBoxLayout()
        act_title = QLabel("Recent Activity")
        act_title.setObjectName("CardTitle")
        act_head.addWidget(act_title)
        act_head.addStretch(1)
        view_all = QPushButton("Open History")
        view_all.setObjectName("GhostButton")
        view_all.clicked.connect(lambda: self.navigate_requested.emit("history"))
        act_head.addWidget(view_all)
        act_lay.addLayout(act_head)

        self.activity_table = QTableWidget(0, 4)
        self.activity_table.setHorizontalHeaderLabels(["Time", "Action", "Status", "Summary"])
        self.activity_table.verticalHeader().setVisible(False)
        self.activity_table.verticalHeader().setDefaultSectionSize(34)
        self.activity_table.setWordWrap(False)
        self.activity_table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.activity_table.setAlternatingRowColors(True)
        self.activity_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.activity_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.activity_table.setMinimumHeight(140)
        self.activity_table.horizontalHeader().setStretchLastSection(True)
        self.activity_table.setColumnWidth(0, 150)
        self.activity_table.setColumnWidth(1, 110)
        self.activity_table.setColumnWidth(2, 95)
        act_lay.addWidget(self.activity_table)
        self._content_layout.addWidget(act_card)

        self._content_layout.addStretch(1)
        self.refresh_drives()
        self.refresh_recent_roots()
        self.refresh_activity()

    def refresh_drives(self, preferred_path: str = "") -> None:
        self._drives = get_available_drives()
        self.drive_combo.blockSignals(True)
        self.drive_combo.clear()
        selected_idx = 0
        preferred_anchor = Path(preferred_path).anchor.lower() if preferred_path else ""
        for idx, drv in enumerate(self._drives):
            self.drive_combo.addItem(f"{drv.mount} ({drv.percent_used:.0f}% used)", idx)
            if preferred_anchor and drv.mount.lower() == preferred_anchor:
                selected_idx = idx
        if self._drives:
            self.drive_combo.setCurrentIndex(selected_idx)
        self.drive_combo.blockSignals(False)
        self._on_drive_changed(selected_idx)

    def _on_drive_changed(self, index: int) -> None:
        if not self._drives or index < 0 or index >= len(self._drives):
            self.card_disk.set_data("—", "No volume available")
            self.disk_bar.set_percent(0)
            self.disk_meta_lbl.setText("No accessible disk drive detected.")
            return
        d = self._drives[index]
        self.card_disk.set_data(f"{d.percent_used:.1f}%", f"{format_bytes(d.free_bytes)} free on {d.mount}")
        self.disk_bar.set_percent(d.percent_used)
        self.disk_meta_lbl.setText(
            f"Volume {d.mount}   ·   Used: {format_bytes(d.used_bytes)}   ·   "
            f"Available: {format_bytes(d.free_bytes)}   ·   Total: {format_bytes(d.total_bytes)}"
        )

    def refresh_recent_roots(self) -> None:
        while self.empty_state.extra_layout.count():
            item = self.empty_state.extra_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        roots = self._service.activity.get_recent_roots(limit=4)
        for row in roots:
            p = row["path"]
            if not Path(p).exists():
                continue
            label = Path(p).name or p
            chip = QPushButton(f"Recent: {label}")
            chip.setObjectName("ChipButton")
            chip.setToolTip(p)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda _=False, target=p: self.open_root_requested.emit(target))
            self.empty_state.extra_layout.addWidget(chip)

    def update_scan_result(self, result: ScanResult) -> None:
        self.empty_state.setVisible(False)
        if result.cancelled:
            self.banner.show_message(
                f"Scan was cancelled after {format_number(result.total_files)} files. Partial metrics shown below.",
                "warning",
            )
        elif result.errors:
            self.banner.show_message(
                f"Scan finished with {len(result.errors)} unreadable item(s) (permission or I/O errors). "
                "Details are recorded in Activity History.",
                "warning",
            )
        elif result.skipped_symlinks:
            self.banner.show_message(
                f"Skipped {result.skipped_symlinks:,} symlink/junction item(s) for traversal safety.",
                "info",
            )
        else:
            self.banner.clear()

        self.card_files.set_data(
            format_number(result.total_files),
            f"Completed in {result.duration_seconds:.2f}s",
        )
        self.card_folders.set_data(
            format_number(result.total_folders),
            f"{result.skipped_system_dirs} system dir(s) skipped" if result.skipped_system_dirs else "Recursive scan",
        )
        self.card_size.set_data(
            format_bytes(result.total_size),
            f"{result.total_size:,} bytes",
        )

        self.refresh_drives(result.root_path)

        # Update donut chart + legend
        slices: list[tuple[str, float, str, int]] = []
        for cat, size in sorted(result.category_sizes.items(), key=lambda kv: kv[1], reverse=True):
            cnt = result.category_counts.get(cat, 0)
            if size > 0 or cnt > 0:
                slices.append((cat, float(size if result.total_size > 0 else cnt), CATEGORY_COLORS.get(cat, "#64748B"), cnt))

        self.donut.set_data(
            slices,
            format_bytes(result.total_size),
            f"{format_number(result.total_files)} files",
        )
        self._rebuild_legend(slices, float(sum(v for _, v, _, _ in slices)))

        top_exts = sorted(result.extension_sizes.items(), key=lambda kv: kv[1], reverse=True)[:6]
        self.ext_bars.set_items(top_exts)
        self.refresh_activity()

    def _rebuild_legend(self, slices: list[tuple[str, float, str, int]], total: float) -> None:
        while self.legend_layout.count():
            item = self.legend_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
            lay = item.layout()
            if lay:
                while lay.count():
                    sub = lay.takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        if not slices:
            empty = QLabel("No files in selected folder")
            empty.setObjectName("MutedLabel")
            self.legend_layout.addWidget(empty)
            return

        for cat, val, color_hex, count in slices:
            pct = (val / total * 100.0) if total > 0 else 0.0
            pct_str = "<0.1%" if 0.0 < pct < 0.1 else f"{pct:.1f}%"
            row = QHBoxLayout()
            row.setSpacing(8)
            dot = QLabel()
            dot.setFixedSize(10, 10)
            dot.setStyleSheet(f"background: {color_hex}; border-radius: 5px;")
            row.addWidget(dot)

            btn = QPushButton(cat)
            btn.setObjectName("GhostButton")
            btn.setStyleSheet("text-align: left; padding: 2px 4px; font-weight: 500;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, c=cat: self.category_selected.emit(c))
            row.addWidget(btn, 1)

            meta = QLabel(f"{count:,} · {pct_str}")
            meta.setObjectName("MutedLabel")
            row.addWidget(meta)
            self.legend_layout.addLayout(row)

    def refresh_activity(self) -> None:
        records = self._service.activity.list_records(limit=8)
        self.activity_table.setRowCount(len(records))
        for r_idx, rec in enumerate(records):
            self.activity_table.setItem(r_idx, 0, QTableWidgetItem(rec.timestamp))
            self.activity_table.setItem(r_idx, 1, QTableWidgetItem(rec.action))
            status_item = QTableWidgetItem(rec.status)
            color = {
                "SUCCESS": "#34D399",
                "WARNING": "#FBBF24",
                "FAILED": "#FB7185",
                "CANCELLED": "#94A3B8",
            }.get(rec.status, "#38BDF8")
            status_item.setForeground(QColor(color))
            self.activity_table.setItem(r_idx, 2, status_item)
            self.activity_table.setItem(r_idx, 3, QTableWidgetItem(rec.summary))
