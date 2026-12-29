"""Left sidebar navigation component with crisp SVG icons and offline privacy badge."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import APP_NAME, APP_VERSION, NAV_ITEMS
from filemind.utils.icons import get_icon, render_pixmap


class Sidebar(QFrame):
    page_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(226)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 18, 0, 14)
        root.setSpacing(4)

        # Brand mark header
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(16, 0, 16, 16)
        brand_row.setSpacing(10)

        logo = QLabel()
        logo.setFixedSize(36, 36)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            "background: rgba(47, 129, 247, 34);"
            "border: 1px solid rgba(34, 211, 238, 86);"
            "border-radius: 10px;"
        )
        logo.setPixmap(render_pixmap("brand_mark", "#22D3EE", size=20, stroke_width=2.0))
        brand_row.addWidget(logo)

        name_col = QVBoxLayout()
        name_col.setSpacing(0)
        title = QLabel(APP_NAME)
        title.setObjectName("BrandTitle")
        sub = QLabel(f"v{APP_VERSION} · Local")
        sub.setObjectName("BrandSub")
        name_col.addWidget(title)
        name_col.addWidget(sub)
        brand_row.addLayout(name_col, 1)
        root.addLayout(brand_row)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        self._icon_names: dict[str, str] = {}

        primary_label = QLabel("WORKSPACE")
        primary_label.setObjectName("NavSectionLabel")
        root.addWidget(primary_label)

        for key, label, icon_name in NAV_ITEMS:
            if key == "history":
                sys_label = QLabel("SYSTEM")
                sys_label.setObjectName("NavSectionLabel")
                root.addSpacing(8)
                root.addWidget(sys_label)

            btn = QPushButton(f"  {label}")
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIcon(get_icon(icon_name, "#94A3B8", size=17, stroke_width=1.85))
            btn.setIconSize(QSize(17, 17))
            btn.clicked.connect(lambda _checked=False, k=key: self._emit_page(k))
            self._group.addButton(btn)
            self._buttons[key] = btn
            self._icon_names[key] = icon_name
            root.addWidget(btn)

        root.addStretch(1)

        # Offline local-only footer pill
        privacy = QFrame()
        privacy.setStyleSheet(
            "QFrame { background: rgba(16, 185, 129, 20);"
            "border: 1px solid rgba(16, 185, 129, 64);"
            "border-radius: 10px; margin: 0 12px; }"
        )
        p_lay = QHBoxLayout(privacy)
        p_lay.setContentsMargins(10, 8, 10, 8)
        p_lay.setSpacing(8)
        shield = QLabel()
        shield.setPixmap(render_pixmap("shield", "#34D399", size=15))
        shield.setStyleSheet("border: none; background: transparent;")
        p_text = QLabel("100% Offline · Local")
        p_text.setStyleSheet("color: #6EE7B7; font-size: 11.5px; font-weight: 600; border: none; background: transparent;")
        p_lay.addWidget(shield)
        p_lay.addWidget(p_text, 1)
        root.addWidget(privacy)

        self.set_active("dashboard")

    def _emit_page(self, key: str) -> None:
        self.set_active(key)
        self.page_selected.emit(key)

    def set_active(self, key: str) -> None:
        for k, btn in self._buttons.items():
            active = k == key
            btn.setChecked(active)
            color = "#22D3EE" if active else "#94A3B8"
            btn.setIcon(get_icon(self._icon_names[k], color, size=17, stroke_width=1.9 if active else 1.8))
