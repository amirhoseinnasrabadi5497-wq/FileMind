"""Shared styled widgets: glass cards, sortable items, size bars, empty/error states."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from filemind.utils.icons import render_pixmap


class GlassCard(QFrame):
    def __init__(self, parent: QWidget | None = None, *, interactive: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self.setProperty("interactive", "true" if interactive else "false")


class SectionHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("PageTitle")
        text_col.addWidget(self.title_label)

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("PageSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        text_col.addWidget(self.subtitle_label)

        layout.addLayout(text_col, 1)
        self.actions_layout = QHBoxLayout()
        self.actions_layout.setSpacing(8)
        layout.addLayout(self.actions_layout)

    def add_action(self, widget: QWidget) -> None:
        self.actions_layout.addWidget(widget)


class SortableItem(QTableWidgetItem):
    """Table item that sorts by raw numeric/timestamp value stored in UserRole."""

    def __init__(self, text: str, sort_value: Any = None) -> None:
        super().__init__(text)
        self._sort_value = text.lower() if sort_value is None else sort_value
        self.setData(Qt.ItemDataRole.UserRole, sort_value)

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, SortableItem):
            a, b = self._sort_value, other._sort_value
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                return a < b
            if isinstance(a, tuple) and isinstance(b, tuple):
                return a < b
            return str(a).lower() < str(b).lower()
        return super().__lt__(other)


class SizeBarDelegate(QStyledItemDelegate):
    """Draws a crisp subtle proportional bar inside a table size cell."""

    def __init__(self, bar_role: int = Qt.ItemDataRole.UserRole + 1, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bar_role = bar_role

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:  # type: ignore[override]
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        ratio = index.data(self._bar_role)

        # Draw row text shifted slightly above the bar so digits never collide with it
        text_opt = QStyleOptionViewItem(opt)
        text_opt.rect = opt.rect.adjusted(0, -3, 0, -5)
        super().paint(painter, text_opt, index)

        if ratio is not None:
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pct = max(0.0, min(1.0, float(ratio)))
            rect = opt.rect.adjusted(10, 0, -10, -4)
            track_rect = QRectF(rect.x(), rect.bottom() - 2.0, rect.width(), 3.0)
            bar_rect = QRectF(rect.x(), rect.bottom() - 2.0, max(2.0, rect.width() * pct), 3.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(148, 163, 184, 38))
            painter.drawRoundedRect(track_rect, 1.5, 1.5)
            painter.setBrush(QColor(34, 211, 238, 210))
            painter.drawRoundedRect(bar_rect, 1.5, 1.5)
            painter.restore()


class BadgePill(QLabel):
    def __init__(self, text: str, color_hex: str = "#38BDF8", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.update_badge(text, color_hex)

    def update_badge(self, text: str, color_hex: str) -> None:
        c = QColor(color_hex)
        self.setText(text)
        self.setStyleSheet(
            f"background: rgba({c.red()}, {c.green()}, {c.blue()}, 34);"
            f"color: {color_hex};"
            f"border: 1px solid rgba({c.red()}, {c.green()}, {c.blue()}, 86);"
            f"border-radius: 10px;"
            f"padding: 2px 9px;"
            f"font-size: 11px;"
            f"font-weight: 600;"
        )


class EmptyStateWidget(GlassCard):
    action_clicked = Signal()

    def __init__(
        self,
        icon_name: str,
        title: str,
        description: str,
        action_text: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setMinimumHeight(248)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 30, 32, 30)
        outer.setSpacing(12)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_holder = QLabel()
        icon_holder.setFixedSize(56, 56)
        icon_holder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_holder.setStyleSheet(
            "background: rgba(47, 129, 247, 28);"
            "border: 1px solid rgba(56, 189, 248, 72);"
            "border-radius: 16px;"
        )
        icon_holder.setPixmap(render_pixmap(icon_name, "#22D3EE", size=26, stroke_width=1.7))
        outer.addWidget(icon_holder, 0, Qt.AlignmentFlag.AlignCenter)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 16px; font-weight: 600; color: #E8EEF7; border: none; background: transparent;")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.title_lbl)

        self.desc_lbl = QLabel(description)
        self.desc_lbl.setStyleSheet("font-size: 13px; color: #94A3B8; border: none; background: transparent;")
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setMinimumWidth(420)
        self.desc_lbl.setMaximumWidth(540)
        self.desc_lbl.setMinimumHeight(38)
        self.desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.desc_lbl, 0, Qt.AlignmentFlag.AlignCenter)

        self.action_btn = QPushButton(action_text)
        self.action_btn.setObjectName("PrimaryButton")
        self.action_btn.setVisible(bool(action_text))
        self.action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_btn.clicked.connect(self.action_clicked.emit)
        outer.addWidget(self.action_btn, 0, Qt.AlignmentFlag.AlignCenter)

        self.extra_layout = QHBoxLayout()
        self.extra_layout.setSpacing(8)
        self.extra_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addLayout(self.extra_layout)

    def set_content(self, title: str, description: str) -> None:
        self.title_lbl.setText(title)
        self.desc_lbl.setText(description)


class HairlineDivider(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(1)
        self.setStyleSheet("background: rgba(148, 163, 184, 28); border: none;")


class StatusBanner(QFrame):
    """Inline error/warning/info banner shown inside pages."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)
        self.icon_lbl = QLabel()
        self.msg_lbl = QLabel("")
        self.msg_lbl.setWordWrap(True)
        layout.addWidget(self.icon_lbl)
        layout.addWidget(self.msg_lbl, 1)
        self.setVisible(False)

    def show_message(self, message: str, level: str = "info") -> None:
        colors = {
            "info": ("#38BDF8", "rgba(56, 189, 248, 22)", "rgba(56, 189, 248, 72)", "info"),
            "warning": ("#FBBF24", "rgba(245, 158, 11, 24)", "rgba(245, 158, 11, 78)", "warning"),
            "error": ("#FB7185", "rgba(244, 63, 94, 26)", "rgba(244, 63, 94, 88)", "warning"),
            "success": ("#34D399", "rgba(16, 185, 129, 24)", "rgba(16, 185, 129, 78)", "check"),
        }
        fg, bg, bd, icon_name = colors.get(level, colors["info"])
        self.setStyleSheet(
            f"QFrame {{ background: {bg}; border: 1px solid {bd}; border-radius: 9px; }}"
        )
        self.icon_lbl.setPixmap(render_pixmap(icon_name, fg, size=16))
        self.msg_lbl.setText(message)
        self.msg_lbl.setStyleSheet(f"color: {fg}; font-size: 12.5px; border: none; background: transparent;")
        self.setVisible(True)

    def clear(self) -> None:
        self.setVisible(False)
        self.msg_lbl.setText("")
