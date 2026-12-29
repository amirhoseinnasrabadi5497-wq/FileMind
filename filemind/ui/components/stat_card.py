"""Metric summary card with subtle icon badge and accent strip."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from filemind.ui.components.widgets import GlassCard
from filemind.utils.icons import render_pixmap


class StatCard(GlassCard):
    def __init__(
        self,
        label: str,
        value: str = "—",
        subtext: str = "",
        icon_name: str = "dashboard",
        accent_hex: str = "#2F81F7",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent, interactive=True)
        self.setMinimumHeight(104)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.label_widget = QLabel(label)
        self.label_widget.setObjectName("StatLabel")
        top.addWidget(self.label_widget, 1)

        c = QColor(accent_hex)
        icon_box = QLabel()
        icon_box.setFixedSize(30, 30)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_box.setStyleSheet(
            f"background: rgba({c.red()}, {c.green()}, {c.blue()}, 32);"
            f"border: 1px solid rgba({c.red()}, {c.green()}, {c.blue()}, 74);"
            f"border-radius: 8px;"
        )
        icon_box.setPixmap(render_pixmap(icon_name, accent_hex, size=15, stroke_width=1.9))
        top.addWidget(icon_box)
        root.addLayout(top)

        self.value_widget = QLabel(value)
        self.value_widget.setObjectName("StatValue")
        root.addWidget(self.value_widget)

        self.sub_widget = QLabel(subtext)
        self.sub_widget.setObjectName("StatSub")
        self.sub_widget.setVisible(bool(subtext))
        root.addWidget(self.sub_widget)

    def set_data(self, value: str, subtext: str = "") -> None:
        self.value_widget.setText(value)
        self.sub_widget.setText(subtext)
        self.sub_widget.setVisible(bool(subtext))
