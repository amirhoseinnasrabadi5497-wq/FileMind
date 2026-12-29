"""Cohesive dark glassmorphism design system for FileMind."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    key: str
    name: str
    bg_root: str
    bg_glow_a: str
    bg_glow_b: str
    sidebar_bg: str
    header_bg: str
    card_bg: str
    card_bg_alt: str
    input_bg: str
    table_bg: str
    table_alt: str
    table_hover: str
    table_selected: str
    border: str
    border_strong: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_soft: str
    cyan: str
    cyan_soft: str
    text_primary: str
    text_secondary: str
    text_muted: str
    success: str
    warning: str
    danger: str
    caption_rgb: tuple[int, int, int]


PALETTES: dict[str, ThemePalette] = {
    "midnight_glass": ThemePalette(
        key="midnight_glass",
        name="Midnight Glass",
        bg_root="#070B12",
        bg_glow_a="#122340",
        bg_glow_b="#0A2530",
        sidebar_bg="rgba(10, 16, 28, 224)",
        header_bg="rgba(9, 14, 25, 212)",
        card_bg="rgba(16, 25, 42, 186)",
        card_bg_alt="rgba(21, 32, 53, 198)",
        input_bg="rgba(10, 16, 28, 215)",
        table_bg="rgba(11, 18, 30, 195)",
        table_alt="rgba(16, 25, 42, 120)",
        table_hover="rgba(47, 129, 247, 36)",
        table_selected="rgba(47, 129, 247, 68)",
        border="rgba(148, 163, 184, 34)",
        border_strong="rgba(56, 189, 248, 92)",
        accent="#2F81F7",
        accent_hover="#4393FF",
        accent_pressed="#1E69D2",
        accent_soft="rgba(47, 129, 247, 36)",
        cyan="#22D3EE",
        cyan_soft="rgba(34, 211, 238, 30)",
        text_primary="#E8EEF7",
        text_secondary="#9BA9BE",
        text_muted="#66768C",
        success="#10B981",
        warning="#F59E0B",
        danger="#F43F5E",
        caption_rgb=(7, 11, 18),
    ),
    "obsidian_slate": ThemePalette(
        key="obsidian_slate",
        name="Obsidian Slate",
        bg_root="#0B0E14",
        bg_glow_a="#182230",
        bg_glow_b="#0D2229",
        sidebar_bg="rgba(14, 18, 26, 232)",
        header_bg="rgba(13, 17, 24, 224)",
        card_bg="rgba(20, 26, 36, 204)",
        card_bg_alt="rgba(26, 34, 46, 214)",
        input_bg="rgba(13, 18, 26, 230)",
        table_bg="rgba(14, 19, 28, 215)",
        table_alt="rgba(22, 28, 39, 140)",
        table_hover="rgba(56, 189, 248, 34)",
        table_selected="rgba(59, 130, 246, 62)",
        border="rgba(148, 163, 184, 38)",
        border_strong="rgba(96, 165, 250, 96)",
        accent="#3B82F6",
        accent_hover="#5294FF",
        accent_pressed="#2563EB",
        accent_soft="rgba(59, 130, 246, 38)",
        cyan="#06B6D4",
        cyan_soft="rgba(6, 182, 212, 32)",
        text_primary="#F1F5F9",
        text_secondary="#A1B0C4",
        text_muted="#6B7B90",
        success="#22C55E",
        warning="#FBBF24",
        danger="#FB7185",
        caption_rgb=(11, 14, 20),
    ),
    "deep_carbon": ThemePalette(
        key="deep_carbon",
        name="Deep Carbon",
        bg_root="#090B0E",
        bg_glow_a="#141B24",
        bg_glow_b="#0C1C22",
        sidebar_bg="rgba(12, 14, 19, 238)",
        header_bg="rgba(11, 13, 18, 232)",
        card_bg="rgba(18, 22, 29, 218)",
        card_bg_alt="rgba(24, 29, 38, 228)",
        input_bg="rgba(12, 15, 20, 238)",
        table_bg="rgba(13, 16, 22, 228)",
        table_alt="rgba(20, 24, 31, 150)",
        table_hover="rgba(34, 211, 238, 30)",
        table_selected="rgba(47, 129, 247, 72)",
        border="rgba(203, 213, 225, 42)",
        border_strong="rgba(34, 211, 238, 108)",
        accent="#2F81F7",
        accent_hover="#4E98FF",
        accent_pressed="#1C6AD8",
        accent_soft="rgba(47, 129, 247, 42)",
        cyan="#22D3EE",
        cyan_soft="rgba(34, 211, 238, 34)",
        text_primary="#F8FAFC",
        text_secondary="#B0BCCB",
        text_muted="#738297",
        success="#10B981",
        warning="#F59E0B",
        danger="#F43F5E",
        caption_rgb=(9, 11, 14),
    ),
}


def get_palette(theme_key: str) -> ThemePalette:
    return PALETTES.get(theme_key, PALETTES["midnight_glass"])


def build_stylesheet(palette: ThemePalette, assets_dir: str = "") -> str:
    p = palette
    check_url = f"{assets_dir}/icons/ui_check.svg".replace("\\", "/") if assets_dir else ""
    down_url = f"{assets_dir}/icons/ui_chevron_down.svg".replace("\\", "/") if assets_dir else ""
    up_url = f"{assets_dir}/icons/ui_chevron_up.svg".replace("\\", "/") if assets_dir else ""
    check_img = f"image: url({check_url});" if check_url else ""
    down_img = f"image: url({down_url}); width: 12px; height: 12px;" if down_url else "image: none;"
    up_img = f"image: url({up_url}); width: 12px; height: 12px;" if up_url else "image: none;"
    return f"""
    QWidget {{
        font-family: "Segoe UI", "Inter", sans-serif;
        font-size: 13px;
        color: {p.text_primary};
        background: transparent;
    }}

    QMainWindow {{
        background: {p.bg_root};
    }}

    QToolTip {{
        background: #0F172A;
        color: {p.text_primary};
        border: 1px solid {p.border_strong};
        border-radius: 6px;
        padding: 5px 9px;
        font-size: 12px;
    }}

    #Sidebar {{
        background: {p.sidebar_bg};
        border-right: 1px solid {p.border};
    }}

    #HeaderBar {{
        background: {p.header_bg};
        border-bottom: 1px solid {p.border};
    }}

    #StatusStrip {{
        background: {p.header_bg};
        border-top: 1px solid {p.border};
    }}

    #BrandTitle {{
        font-size: 17px;
        font-weight: 700;
        color: {p.text_primary};
        letter-spacing: -0.3px;
    }}

    #BrandSub {{
        font-size: 11px;
        color: {p.text_muted};
    }}

    #NavSectionLabel {{
        font-size: 10px;
        font-weight: 700;
        color: {p.text_muted};
        letter-spacing: 0.9px;
        padding: 8px 14px 4px 14px;
    }}

    QPushButton#NavButton {{
        text-align: left;
        padding: 9px 14px;
        margin: 1px 10px;
        border-radius: 9px;
        border: 1px solid transparent;
        color: {p.text_secondary};
        font-size: 13px;
        font-weight: 500;
        background: transparent;
    }}

    QPushButton#NavButton:hover {{
        background: rgba(148, 163, 184, 22);
        color: {p.text_primary};
    }}

    QPushButton#NavButton:checked {{
        background: {p.accent_soft};
        border: 1px solid rgba(47, 129, 247, 88);
        color: #FFFFFF;
        font-weight: 600;
    }}

    QFrame#GlassCard {{
        background: {p.card_bg};
        border: 1px solid {p.border};
        border-radius: 12px;
    }}

    QFrame#GlassCard[interactive="true"]:hover {{
        background: {p.card_bg_alt};
        border: 1px solid {p.border_strong};
    }}

    QFrame#InsetPanel {{
        background: {p.input_bg};
        border: 1px solid {p.border};
        border-radius: 10px;
    }}

    QLabel#PageTitle {{
        font-size: 21px;
        font-weight: 700;
        color: {p.text_primary};
        letter-spacing: -0.4px;
    }}

    QLabel#PageSubtitle {{
        font-size: 12.5px;
        color: {p.text_secondary};
    }}

    QLabel#CardTitle {{
        font-size: 13.5px;
        font-weight: 600;
        color: {p.text_primary};
    }}

    QLabel#StatLabel {{
        font-size: 12px;
        font-weight: 500;
        color: {p.text_secondary};
    }}

    QLabel#StatValue {{
        font-size: 23px;
        font-weight: 700;
        color: {p.text_primary};
        letter-spacing: -0.5px;
    }}

    QLabel#StatSub {{
        font-size: 11.5px;
        color: {p.text_muted};
    }}

    QLabel#MutedLabel {{
        color: {p.text_muted};
        font-size: 12px;
    }}

    QLabel#MonoLabel {{
        font-family: "Cascadia Code", "Consolas", monospace;
        font-size: 12px;
        color: {p.text_secondary};
    }}

    QLabel#RootPill {{
        background: {p.input_bg};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 5px 11px;
        font-family: "Cascadia Code", "Consolas", monospace;
        font-size: 12px;
        color: {p.text_secondary};
    }}

    /* Buttons */
    QPushButton {{
        background: rgba(30, 41, 59, 175);
        color: {p.text_primary};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 7px 14px;
        font-weight: 500;
    }}

    QPushButton:hover {{
        background: rgba(45, 60, 86, 200);
        border: 1px solid {p.border_strong};
    }}

    QPushButton:pressed {{
        background: rgba(25, 36, 56, 230);
    }}

    QPushButton:disabled {{
        color: {p.text_muted};
        background: rgba(15, 23, 42, 110);
        border: 1px solid rgba(148, 163, 184, 18);
    }}

    QPushButton#PrimaryButton {{
        background: {p.accent};
        color: #FFFFFF;
        border: 1px solid rgba(147, 197, 253, 85);
        font-weight: 600;
    }}

    QPushButton#PrimaryButton:hover {{
        background: {p.accent_hover};
        border: 1px solid rgba(186, 230, 253, 140);
    }}

    QPushButton#PrimaryButton:pressed {{
        background: {p.accent_pressed};
    }}

    QPushButton#PrimaryButton:disabled {{
        background: rgba(47, 129, 247, 65);
        color: rgba(255, 255, 255, 110);
        border: 1px solid rgba(47, 129, 247, 40);
    }}

    QPushButton#CyanButton {{
        background: {p.cyan_soft};
        color: {p.cyan};
        border: 1px solid rgba(34, 211, 238, 86);
        font-weight: 600;
    }}

    QPushButton#CyanButton:hover {{
        background: rgba(34, 211, 238, 52);
        border: 1px solid rgba(34, 211, 238, 145);
    }}

    QPushButton#DangerButton {{
        background: rgba(244, 63, 94, 34);
        color: #FDA4AF;
        border: 1px solid rgba(244, 63, 94, 96);
        font-weight: 600;
    }}

    QPushButton#DangerButton:hover {{
        background: rgba(244, 63, 94, 64);
        color: #FFFFFF;
        border: 1px solid rgba(251, 113, 133, 170);
    }}

    QPushButton#DangerButton:disabled {{
        background: rgba(244, 63, 94, 14);
        color: rgba(253, 164, 175, 85);
        border: 1px solid rgba(244, 63, 94, 32);
    }}

    QPushButton#ChipButton {{
        background: rgba(22, 34, 54, 190);
        color: {p.text_secondary};
        border: 1px solid {p.border};
        border-radius: 14px;
        padding: 4px 12px;
        font-size: 12px;
    }}

    QPushButton#ChipButton:hover {{
        color: {p.text_primary};
        border-color: {p.cyan};
        background: {p.cyan_soft};
    }}

    QPushButton#GhostButton {{
        background: transparent;
        border: 1px solid transparent;
        color: {p.text_secondary};
        padding: 5px 8px;
        border-radius: 7px;
    }}

    QPushButton#GhostButton:hover {{
        background: rgba(148, 163, 184, 26);
        color: {p.text_primary};
    }}

    /* Inputs */
    QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {{
        background: {p.input_bg};
        color: {p.text_primary};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 6px 10px;
        selection-background-color: {p.accent};
        selection-color: #FFFFFF;
    }}

    QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus,
    QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {{
        border: 1px solid {p.accent};
    }}

    QComboBox::drop-down {{
        border: none;
        width: 26px;
        subcontrol-origin: padding;
        subcontrol-position: top right;
    }}

    QComboBox::down-arrow {{
        {down_img}
        margin-right: 8px;
    }}

    QDateEdit::drop-down {{
        border: none;
        width: 24px;
    }}

    QDateEdit::down-arrow {{
        {down_img}
        margin-right: 6px;
    }}

    QSpinBox::up-button, QDoubleSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 22px;
        border: none;
        border-left: 1px solid rgba(148, 163, 184, 24);
        border-top-right-radius: 7px;
        background: rgba(30, 41, 59, 130);
    }}

    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 22px;
        border: none;
        border-left: 1px solid rgba(148, 163, 184, 24);
        border-bottom-right-radius: 7px;
        background: rgba(30, 41, 59, 130);
    }}

    QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
    QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
        background: rgba(47, 129, 247, 70);
    }}

    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
        {up_img}
    }}

    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
        {down_img}
    }}

    QComboBox QAbstractItemView {{
        background: #0F172A;
        color: {p.text_primary};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        padding: 4px;
        selection-background-color: {p.accent_soft};
        selection-color: #FFFFFF;
        outline: 0;
    }}

    QCheckBox {{
        spacing: 8px;
        color: {p.text_secondary};
    }}

    QCheckBox:hover {{
        color: {p.text_primary};
    }}

    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid rgba(148, 163, 184, 96);
        background: {p.input_bg};
    }}

    QCheckBox::indicator:checked {{
        background: {p.accent};
        border: 1px solid {p.accent_hover};
        {check_img}
    }}

    QTreeWidget::indicator {{
        width: 15px;
        height: 15px;
        border-radius: 4px;
        border: 1px solid rgba(148, 163, 184, 96);
        background: {p.input_bg};
    }}

    QTreeWidget::indicator:checked, QTableWidget::indicator:checked {{
        background: {p.accent};
        border: 1px solid {p.accent_hover};
        {check_img}
    }}

    QTableWidget::indicator {{
        width: 15px;
        height: 15px;
        border-radius: 4px;
        border: 1px solid rgba(148, 163, 184, 96);
        background: {p.input_bg};
    }}

    QCheckBox::indicator:disabled {{
        opacity: 0.45;
    }}

    /* Tables & Trees */
    QTableWidget, QTreeWidget, QListWidget {{
        background: {p.table_bg};
        alternate-background-color: {p.table_alt};
        border: 1px solid {p.border};
        border-radius: 10px;
        gridline-color: rgba(148, 163, 184, 18);
        outline: 0;
        color: {p.text_primary};
    }}

    QTableWidget::item, QTreeWidget::item, QListWidget::item {{
        padding: 6px 9px;
        border: none;
    }}

    QTableWidget::item:hover, QTreeWidget::item:hover, QListWidget::item:hover {{
        background: {p.table_hover};
    }}

    QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected {{
        background: {p.table_selected};
        color: #FFFFFF;
    }}

    QHeaderView {{
        background: transparent;
    }}

    QHeaderView::section {{
        background: rgba(15, 24, 40, 238);
        color: {p.text_secondary};
        border: none;
        border-bottom: 1px solid {p.border};
        border-right: 1px solid rgba(148, 163, 184, 16);
        padding: 8px 10px;
        font-size: 11.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }}

    QHeaderView::section:hover {{
        color: {p.text_primary};
        background: rgba(25, 38, 62, 238);
    }}

    QTableCornerButton::section {{
        background: rgba(15, 24, 40, 238);
        border: none;
        border-bottom: 1px solid {p.border};
    }}

    /* Progress Bar */
    QProgressBar {{
        background: rgba(15, 23, 42, 200);
        border: 1px solid {p.border};
        border-radius: 5px;
        text-align: center;
        color: transparent;
        min-height: 7px;
        max-height: 7px;
    }}

    QProgressBar::chunk {{
        border-radius: 4px;
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {p.accent},
            stop:1 {p.cyan}
        );
    }}

    /* Scrollbars */
    QScrollArea {{
        border: none;
        background: transparent;
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 9px;
        margin: 2px;
    }}

    QScrollBar::handle:vertical {{
        background: rgba(148, 163, 184, 72);
        border-radius: 4px;
        min-height: 28px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: rgba(148, 163, 184, 128);
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
        height: 0px;
    }}

    QScrollBar:horizontal {{
        background: transparent;
        height: 9px;
        margin: 2px;
    }}

    QScrollBar::handle:horizontal {{
        background: rgba(148, 163, 184, 72);
        border-radius: 4px;
        min-width: 28px;
    }}

    QScrollBar::handle:horizontal:hover {{
        background: rgba(148, 163, 184, 128);
    }}

    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: none;
        width: 0px;
    }}

    /* Context Menu */
    QMenu {{
        background: #0D1524;
        border: 1px solid {p.border_strong};
        border-radius: 10px;
        padding: 5px;
    }}

    QMenu::item {{
        padding: 7px 18px 7px 12px;
        border-radius: 6px;
        color: {p.text_primary};
    }}

    QMenu::item:selected {{
        background: {p.accent_soft};
        color: #FFFFFF;
    }}

    QMenu::separator {{
        height: 1px;
        background: {p.border};
        margin: 4px 8px;
    }}

    /* Splitter */
    QSplitter::handle {{
        background: rgba(148, 163, 184, 24);
    }}

    QSplitter::handle:hover {{
        background: {p.accent};
    }}

    /* Dialog */
    QDialog, QMessageBox {{
        background: #0B1220;
    }}

    QCalendarWidget QWidget {{
        background: #0F172A;
        color: {p.text_primary};
    }}
    """
