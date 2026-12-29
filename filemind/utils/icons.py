"""Crisp inline SVG icon renderer powered by QtSvg (zero emoji icons)."""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_ICON_PATHS: dict[str, str] = {
    "dashboard": (
        '<rect x="3" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.5"/>'
    ),
    "folder": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
    ),
    "folder_open": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v1"/>'
        '<path d="M3 18l2.2-6.5A2 2 0 0 1 7.1 10h12.3a1.5 1.5 0 0 1 1.4 2l-1.8 5.2A2 2 0 0 1 17.1 18.5H5a2 2 0 0 1-2-1.5z"/>'
    ),
    "organize": (
        '<path d="M4 6h7M4 12h11M4 18h7"/>'
        '<path d="M16 5l4 4-4 4"/>'
        '<path d="M14 9h6"/>'
    ),
    "duplicates": (
        '<rect x="8" y="8" width="12" height="12" rx="2"/>'
        '<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'
    ),
    "bars": (
        '<path d="M4 20h16"/>'
        '<rect x="6" y="11" width="3" height="6" rx="0.8"/>'
        '<rect x="10.5" y="6" width="3" height="11" rx="0.8"/>'
        '<rect x="15" y="9" width="3" height="8" rx="0.8"/>'
    ),
    "search": (
        '<circle cx="11" cy="11" r="6.5"/>'
        '<path d="M20 20l-4.2-4.2"/>'
    ),
    "inspect": (
        '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 3v5h5"/>'
        '<circle cx="11.5" cy="14" r="2.2"/>'
        '<path d="M13.2 15.7l1.8 1.8"/>'
    ),
    "history": (
        '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/>'
        '<path d="M3 3v5h5"/>'
        '<path d="M12 7v5l3 2"/>'
    ),
    "settings": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
    ),
    "refresh": (
        '<path d="M21 12a9 9 0 1 1-2.6-6.3L21 8"/>'
        '<path d="M21 3v5h-5"/>'
    ),
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
    "trash": (
        '<path d="M4 7h16"/>'
        '<path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>'
        '<path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12"/>'
    ),
    "undo": (
        '<path d="M9 14L4 9l5-5"/>'
        '<path d="M20 20v-7a4 4 0 0 0-4-4H4"/>'
    ),
    "download": (
        '<path d="M12 3v12"/>'
        '<path d="M7 10l5 5 5-5"/>'
        '<path d="M4 19h16"/>'
    ),
    "copy": (
        '<rect x="9" y="9" width="11" height="11" rx="2"/>'
        '<path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3"/>'
    ),
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "warning": (
        '<path d="M12 4L3 20h18L12 4z"/>'
        '<path d="M12 10v4M12 17h.01"/>'
    ),
    "shield": (
        '<path d="M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z"/>'
        '<path d="M9 12l2 2 4-4"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 11v5M12 8h.01"/>'
    ),
    "external": (
        '<path d="M14 4h6v6"/>'
        '<path d="M10 14L20 4"/>'
        '<path d="M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5"/>'
    ),
    "arrow_up": (
        '<path d="M12 19V5"/>'
        '<path d="M6 11l6-6 6 6"/>'
    ),
    "chevron_right": '<path d="M9 6l6 6-6 6"/>',
    "hard_drive": (
        '<rect x="3" y="13" width="18" height="7" rx="2"/>'
        '<path d="M5.5 5h13l2.5 8H3z"/>'
        '<circle cx="16.5" cy="16.5" r="1"/>'
    ),
    "file": (
        '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 3v5h5"/>'
    ),
    "image": (
        '<rect x="3" y="5" width="18" height="14" rx="2"/>'
        '<circle cx="8.5" cy="10" r="1.5"/>'
        '<path d="M21 15l-5-5L5 19"/>'
    ),
    "document": (
        '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 3v5h5M9 13h6M9 17h4"/>'
    ),
    "video": (
        '<rect x="3" y="6" width="13" height="12" rx="2"/>'
        '<path d="M16 10l5-3v10l-5-3z"/>'
    ),
    "audio": (
        '<path d="M9 18V6l11-2v12"/>'
        '<circle cx="6.5" cy="18" r="2.5"/>'
        '<circle cx="17.5" cy="16" r="2.5"/>'
    ),
    "archive": (
        '<rect x="4" y="4" width="16" height="16" rx="2"/>'
        '<path d="M10 4v16M10 8h2M10 12h2M10 16h2"/>'
    ),
    "code": (
        '<path d="M8 8l-4 4 4 4"/>'
        '<path d="M16 8l4 4-4 4"/>'
        '<path d="M13 6l-2 12"/>'
    ),
    "installer": (
        '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/>'
        '<path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>'
    ),
    "hash": (
        '<path d="M5 9h14M5 15h14M10 4L8 20M16 4l-2 16"/>'
    ),
    "brand_mark": (
        '<path d="M12 2.5l8 4.2v6.6c0 4.5-3.4 7.8-8 9.2-4.6-1.4-8-4.7-8-9.2V6.7l8-4.2z"/>'
        '<path d="M8.5 11.5L12 8.2l3.5 3.3"/>'
        '<path d="M8.5 15l3.5-3.3 3.5 3.3"/>'
    ),
}

CATEGORY_ICON_MAP: dict[str, str] = {
    "Folder": "folder",
    "Images": "image",
    "Documents": "document",
    "Videos": "video",
    "Audio": "audio",
    "Archives": "archive",
    "Code": "code",
    "Installers": "installer",
    "Others": "file",
}


def build_svg_bytes(name: str, color: str = "#CBD5E1", stroke_width: float = 1.8) -> QByteArray:
    body = _ICON_PATHS.get(name, _ICON_PATHS["file"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    return QByteArray(svg.encode("utf-8"))


@lru_cache(maxsize=256)
def render_pixmap(name: str, color: str = "#CBD5E1", size: int = 20, stroke_width: float = 1.8) -> QPixmap:
    # Render at 2x for crisp HiDPI scaling
    px = max(16, size * 2)
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(build_svg_bytes(name, color, stroke_width))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, px, px))
    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return pixmap


def get_icon(name: str, color: str = "#CBD5E1", size: int = 20, stroke_width: float = 1.8) -> QIcon:
    return QIcon(render_pixmap(name, color, size, stroke_width))


def get_category_icon(category: str, size: int = 16) -> QIcon:
    from filemind.constants import CATEGORY_COLORS

    icon_name = CATEGORY_ICON_MAP.get(category, "file")
    color = "#38BDF8" if category == "Folder" else CATEGORY_COLORS.get(category, "#94A3B8")
    return get_icon(icon_name, color=color, size=size, stroke_width=1.85)
