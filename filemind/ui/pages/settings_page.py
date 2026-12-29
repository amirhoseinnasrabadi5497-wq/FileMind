"""Settings page: persisted themes, scan defaults, safety policies, diagnostics, logs."""

from __future__ import annotations

import platform

from PySide6 import QtCore
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import APP_NAME, APP_VERSION, THEMES
from filemind.services.app_service import AppService
from filemind.ui.components.dialogs import show_confirm_dialog
from filemind.ui.components.widgets import BadgePill, GlassCard, SectionHeader, StatusBanner
from filemind.utils.formatting import format_bytes
from filemind.utils.icons import get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer


class SettingsPage(QWidget):
    def __init__(self, service: AppService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 22, 24, 24)
        layout.setSpacing(14)
        scroll.setWidget(container)

        header = SectionHeader(
            "Settings",
            "Preferences persist locally in SQLite across restarts.",
        )
        btn_reset = QPushButton("Reset Defaults")
        btn_reset.clicked.connect(self._reset_defaults)
        header.add_action(btn_reset)

        btn_save = QPushButton("Save Settings")
        btn_save.setObjectName("PrimaryButton")
        btn_save.setIcon(get_icon("check", "#FFFFFF", size=14))
        btn_save.clicked.connect(self._save)
        header.add_action(btn_save)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        # Appearance card
        app_card = GlassCard()
        a_lay = QVBoxLayout(app_card)
        a_lay.setContentsMargins(18, 16, 18, 16)
        a_lay.setSpacing(10)
        t1 = QLabel("Appearance")
        t1.setObjectName("CardTitle")
        a_lay.addWidget(t1)

        a_form = QFormLayout()
        a_form.setVerticalSpacing(10)
        self.theme_combo = QComboBox()
        for key, label in THEMES.items():
            self.theme_combo.addItem(label, key)
        a_form.addRow("Color Theme", self.theme_combo)

        self.chk_reduced_motion = QCheckBox("Reduce UI page transition animations")
        a_form.addRow("Motion", self.chk_reduced_motion)
        a_lay.addLayout(a_form)
        layout.addWidget(app_card)

        # Scan behavior card
        scan_card = GlassCard()
        s_lay = QVBoxLayout(scan_card)
        s_lay.setContentsMargins(18, 16, 18, 16)
        s_lay.setSpacing(10)
        t2 = QLabel("Default Scan Behavior")
        t2.setObjectName("CardTitle")
        s_lay.addWidget(t2)

        s_form = QFormLayout()
        s_form.setVerticalSpacing(10)
        self.chk_hidden = QCheckBox("Include hidden files and dotfiles")
        self.chk_skip_sys = QCheckBox("Skip protected system directories ($Recycle.Bin, System Volume Information)")
        self.chk_symlinks = QCheckBox("Follow directory symlinks / NTFS junctions (not recommended)")
        self.min_dup_spin = QSpinBox()
        self.min_dup_spin.setRange(0, 1024 * 1024 * 100)
        self.min_dup_spin.setSuffix(" bytes")
        self.min_dup_spin.setSingleStep(1)

        root_row = QHBoxLayout()
        self.default_root_edit = QLineEdit()
        self.default_root_edit.setPlaceholderText("None — prompt user manually (never auto-scans C:)")
        root_row.addWidget(self.default_root_edit, 1)
        btn_browse_root = QPushButton("Browse...")
        btn_browse_root.clicked.connect(self._browse_default_root)
        root_row.addWidget(btn_browse_root)

        s_form.addRow("Hidden Files", self.chk_hidden)
        s_form.addRow("System Folders", self.chk_skip_sys)
        s_form.addRow("Symlink Guard", self.chk_symlinks)
        s_form.addRow("Min Duplicate Size", self.min_dup_spin)
        s_form.addRow("Startup Folder", root_row)
        s_lay.addLayout(s_form)
        layout.addWidget(scan_card)

        # Confirmation & Safety card
        conf_card = GlassCard()
        c_lay = QVBoxLayout(conf_card)
        c_lay.setContentsMargins(18, 16, 18, 16)
        c_lay.setSpacing(10)
        t3 = QLabel("Confirmation Preferences & Safety Policy")
        t3.setObjectName("CardTitle")
        c_lay.addWidget(t3)

        self.chk_confirm_large = QCheckBox("Warn before indexing folders with more than 50,000 files")
        self.chk_confirm_clear = QCheckBox("Ask for confirmation before clearing Activity History")
        c_lay.addWidget(self.chk_confirm_large)
        c_lay.addWidget(self.chk_confirm_clear)

        lock_row = QHBoxLayout()
        lock_badge = BadgePill("ENFORCED BY POLICY", "#10B981")
        lock_note = QLabel(
            "Smart Organize moves, Recycle Bin removals, and overwrite protection always require explicit confirmation."
        )
        lock_note.setObjectName("MutedLabel")
        lock_note.setWordWrap(True)
        lock_row.addWidget(lock_badge)
        lock_row.addWidget(lock_note, 1)
        c_lay.addLayout(lock_row)
        layout.addWidget(conf_card)

        # Storage, Logs & Application Info card
        info_card = GlassCard()
        i_lay = QVBoxLayout(info_card)
        i_lay.setContentsMargins(18, 16, 18, 16)
        i_lay.setSpacing(10)
        t4 = QLabel("Application Info, Database & Logs")
        t4.setObjectName("CardTitle")
        i_lay.addWidget(t4)

        i_form = QFormLayout()
        i_form.setVerticalSpacing(9)
        i_form.addRow("Application", QLabel(f"{APP_NAME} v{APP_VERSION} (100% Local · Offline)"))
        i_form.addRow("Runtime", QLabel(f"Python {platform.python_version()} · Qt {QtCore.qVersion()} · {platform.platform()}"))

        db_row = QHBoxLayout()
        self.db_lbl = QLineEdit(str(self._service.paths.db_path))
        self.db_lbl.setReadOnly(True)
        self.db_lbl.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;")
        db_row.addWidget(self.db_lbl, 1)
        btn_cp_db = QPushButton("Copy")
        btn_cp_db.clicked.connect(lambda: QGuiApplication.clipboard().setText(str(self._service.paths.db_path)))
        btn_open_db = QPushButton("Open Folder")
        btn_open_db.clicked.connect(lambda: reveal_in_explorer(self._service.paths.db_path))
        db_row.addWidget(btn_cp_db)
        db_row.addWidget(btn_open_db)
        i_form.addRow("SQLite Database", db_row)

        self.db_meta_lbl = QLabel("")
        self.db_meta_lbl.setObjectName("MutedLabel")
        i_form.addRow("Database Stats", self.db_meta_lbl)

        log_row = QHBoxLayout()
        self.log_lbl = QLineEdit(str(self._service.paths.log_path))
        self.log_lbl.setReadOnly(True)
        self.log_lbl.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;")
        log_row.addWidget(self.log_lbl, 1)
        btn_open_log = QPushButton("Open Log")
        btn_open_log.clicked.connect(self._open_log)
        btn_log_dir = QPushButton("Logs Folder")
        btn_log_dir.clicked.connect(lambda: reveal_in_explorer(self._service.paths.logs_dir))
        log_row.addWidget(btn_open_log)
        log_row.addWidget(btn_log_dir)
        i_form.addRow("Log File", log_row)

        i_lay.addLayout(i_form)
        layout.addWidget(info_card)
        layout.addStretch(1)

        self.load_from_service()

    def _on_theme_applied(self, _key: str) -> None:
        pass

    def load_from_service(self) -> None:
        s = self._service.get_settings()
        idx = self.theme_combo.findData(str(s.get("theme", "midnight_glass")))
        self.theme_combo.setCurrentIndex(max(0, idx))
        self.chk_reduced_motion.setChecked(bool(s.get("reduced_motion", False)))
        self.chk_hidden.setChecked(bool(s.get("include_hidden", True)))
        self.chk_skip_sys.setChecked(bool(s.get("skip_system_dirs", True)))
        self.chk_symlinks.setChecked(bool(s.get("follow_symlinks", False)))
        self.min_dup_spin.setValue(int(s.get("min_duplicate_size_bytes", 1)))
        self.default_root_edit.setText(str(s.get("default_root", "")))
        self.chk_confirm_large.setChecked(bool(s.get("confirm_large_scan", True)))
        self.chk_confirm_clear.setChecked(bool(s.get("confirm_clear_history", True)))
        self.refresh_db_stats()

    def refresh_db_stats(self) -> None:
        db_bytes = self._service.db.size_bytes()
        log_count = self._service.activity.count()
        self.db_meta_lbl.setText(f"{format_bytes(db_bytes)} on disk  ·  {log_count:,} activity record(s)")

    def _browse_default_root(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose Optional Startup Folder")
        if folder:
            self.default_root_edit.setText(folder)

    def _save(self) -> None:
        if self.chk_symlinks.isChecked():
            ok = show_confirm_dialog(
                self,
                "Enable Symlink Traversal?",
                "Following directory symlinks or NTFS junctions can cause scans to cross volume boundaries or "
                "re-index duplicate folders. Continue?",
                confirm_text="Enable Anyway",
                danger=True,
            )
            if not ok:
                self.chk_symlinks.setChecked(False)

        theme_key = str(self.theme_combo.currentData())
        updates = {
            "theme": theme_key,
            "reduced_motion": self.chk_reduced_motion.isChecked(),
            "include_hidden": self.chk_hidden.isChecked(),
            "skip_system_dirs": self.chk_skip_sys.isChecked(),
            "follow_symlinks": self.chk_symlinks.isChecked(),
            "min_duplicate_size_bytes": int(self.min_dup_spin.value()),
            "default_root": self.default_root_edit.text().strip(),
            "confirm_large_scan": self.chk_confirm_large.isChecked(),
            "confirm_clear_history": self.chk_confirm_clear.isChecked(),
        }
        self._service.save_settings(updates)
        self._service.activity.log(
            "SETTINGS",
            "SUCCESS",
            f"Saved settings (theme={theme_key})",
            details=updates,
        )
        self.banner.show_message("Settings saved to local SQLite database.", "success")
        self.refresh_db_stats()
        self.on_settings_saved(theme_key)

    def on_settings_saved(self, theme_key: str) -> None:
        """Hook connected by MainWindow to live-apply theme changes."""

    def _reset_defaults(self) -> None:
        ok = show_confirm_dialog(
            self,
            "Reset Settings to Defaults",
            "Restore all FileMind preferences to their safe default values?",
            confirm_text="Reset Defaults",
        )
        if not ok:
            return
        self._service.settings.reset_defaults()
        self.load_from_service()
        self.banner.show_message("Settings restored to defaults.", "info")
        self.on_settings_saved(str(self.theme_combo.currentData()))

    def _open_log(self) -> None:
        try:
            open_file_native(self._service.paths.log_path)
        except OSError as exc:
            QMessageBox.warning(self, "Cannot Open Log", str(exc))
