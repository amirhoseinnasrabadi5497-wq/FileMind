"""Custom QPainter charts: interactive Donut Chart, Extension Bars, and Disk Usage Bar."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from filemind.utils.formatting import format_bytes


class DonutChartWidget(QWidget):
    """Crisp anti-aliased ring chart showing file type distribution."""

    slice_clicked = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._slices: list[tuple[str, float, str, int]] = []  # (label, value, color, count)
        self._total: float = 0.0
        self._hovered: str | None = None
        self._center_title: str = "No Data"
        self._center_sub: str = "Scan a folder"
        self.setMinimumSize(184, 184)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_data(
        self,
        slices: list[tuple[str, float, str, int]],
        center_title: str,
        center_sub: str = "",
    ) -> None:
        self._slices = [(lbl, val, col, cnt) for lbl, val, col, cnt in slices if val > 0]
        self._total = sum(val for _, val, _, _ in self._slices)
        self._center_title = center_title
        self._center_sub = center_sub
        self._hovered = None
        self.update()

    def _hit_test(self, pos: QPointF) -> str | None:
        if self._total <= 0:
            return None
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        dx, dy = pos.x() - cx, pos.y() - cy
        dist = math.hypot(dx, dy)
        outer_r = min(w, h) * 0.44
        inner_r = outer_r * 0.62
        if not (inner_r <= dist <= outer_r + 6):
            return None

        # Angle clockwise from 12 o'clock in degrees [0, 360)
        angle = (math.degrees(math.atan2(dy, dx)) + 90.0) % 360.0
        acc = 0.0
        for label, value, _, _ in self._slices:
            span = (value / self._total) * 360.0
            if acc <= angle < acc + span:
                return label
            acc += span
        return None

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        hit = self._hit_test(event.position())
        if hit != self._hovered:
            self._hovered = hit
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if self._hovered is not None:
            self._hovered = None
            self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            hit = self._hit_test(event.position())
            if hit:
                self.slice_clicked.emit(hit)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        size = min(w, h) * 0.80
        rect = QRectF((w - size) / 2.0, (h - size) / 2.0, size, size)
        ring_w = max(14.0, size * 0.16)

        if self._total <= 0 or not self._slices:
            pen = QPen(QColor(148, 163, 184, 38), ring_w)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawArc(rect, 0, 360 * 16)
        else:
            start_deg = 90.0
            gap_deg = 1.6 if len(self._slices) > 1 else 0.0
            for label, value, color_hex, _ in self._slices:
                span_deg = (value / self._total) * 360.0
                draw_span = max(0.8, span_deg - gap_deg)
                is_hover = label == self._hovered
                draw_rect = rect.adjusted(-3, -3, 3, 3) if is_hover else rect
                pen = QPen(QColor(color_hex), ring_w + (3.5 if is_hover else 0.0))
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
                painter.setPen(pen)
                painter.drawArc(draw_rect, int((start_deg - draw_span) * 16), int(draw_span * 16))
                start_deg -= span_deg

        # Center text
        center_title = self._center_title
        center_sub = self._center_sub
        if self._hovered and self._total > 0:
            for label, value, _, count in self._slices:
                if label == self._hovered:
                    pct = (value / self._total) * 100.0
                    center_title = f"{pct:.1f}%"
                    center_sub = f"{label} · {count:,}"
                    break

        title_font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        sub_font = QFont("Segoe UI", 9)
        cx_rect = QRectF(w * 0.18, h * 0.36, w * 0.64, h * 0.18)
        sub_rect = QRectF(w * 0.18, h * 0.52, w * 0.64, h * 0.16)

        painter.setFont(title_font)
        painter.setPen(QColor("#E8EEF7"))
        painter.drawText(cx_rect, Qt.AlignmentFlag.AlignCenter, center_title)

        painter.setFont(sub_font)
        painter.setPen(QColor("#94A3B8"))
        painter.drawText(sub_rect, Qt.AlignmentFlag.AlignCenter, center_sub)
        painter.end()


class ExtensionBarsWidget(QWidget):
    """Horizontal bar visualization for top file extensions by disk footprint."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[tuple[str, int]] = []
        self.setMinimumHeight(156)

    def set_items(self, items: list[tuple[str, int]]) -> None:
        self._items = items[:6]
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if not self._items:
            painter.setFont(QFont("Segoe UI", 10))
            painter.setPen(QColor("#66768C"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No scanned files yet")
            painter.end()
            return

        max_val = max(val for _, val in self._items) or 1
        row_h = max(26, self.height() // max(1, len(self._items)))
        label_w = 78
        val_w = 82
        bar_area_w = max(40, self.width() - label_w - val_w - 16)
        colors = ("#2F81F7", "#22D3EE", "#38BDF8", "#2DD4BF", "#60A5FA", "#64748B")

        for idx, (ext, size) in enumerate(self._items):
            y = idx * row_h
            # Label
            painter.setFont(QFont("Cascadia Code", 9))
            painter.setPen(QColor("#CBD5E1"))
            painter.drawText(
                QRectF(0, y, label_w, row_h),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                ext[:10],
            )
            # Track
            track_y = y + (row_h - 8) / 2.0
            track_rect = QRectF(label_w + 6, track_y, bar_area_w, 8)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(148, 163, 184, 30))
            painter.drawRoundedRect(track_rect, 4, 4)

            # Bar
            frac = max(0.02, size / max_val)
            bar_rect = QRectF(label_w + 6, track_y, bar_area_w * frac, 8)
            painter.setBrush(QColor(colors[idx % len(colors)]))
            painter.drawRoundedRect(bar_rect, 4, 4)

            # Value
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(
                QRectF(label_w + 12 + bar_area_w, y, val_w, row_h),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                format_bytes(size),
            )
        painter.end()


class DiskUsageBar(QWidget):
    """Compact high-contrast volume usage meter."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._percent: float = 0.0
        self.setFixedHeight(10)

    def set_percent(self, percent: float) -> None:
        self._percent = max(0.0, min(100.0, percent))
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0, 0, self.width(), self.height())
        path = QPainterPath()
        path.addRoundedRect(r, 5, 5)
        painter.setClipPath(path)
        painter.fillRect(r, QColor(148, 163, 184, 32))

        fill_w = r.width() * (self._percent / 100.0)
        if fill_w > 0:
            color = "#22D3EE" if self._percent < 75 else ("#F59E0B" if self._percent < 90 else "#F43F5E")
            painter.fillRect(QRectF(0, 0, fill_w, r.height()), QColor(color))
        painter.end()
