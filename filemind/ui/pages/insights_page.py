"""File Insights page: metadata, attributes, local safe preview, and on-demand SHA-256 verification."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from filemind.constants import CATEGORY_COLORS, MAX_IMAGE_PREVIEW_BYTES
from filemind.core.insights import inspect_file
from filemind.ui.components.widgets import (
    BadgePill,
    EmptyStateWidget,
    GlassCard,
    SectionHeader,
    StatusBanner,
)
from filemind.utils.formatting import format_bytes_exact, format_timestamp
from filemind.utils.icons import get_icon
from filemind.utils.platform_win import open_file_native, reveal_in_explorer


class InsightsPage(QWidget):
    hash_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._current_path: str = ""
        self._current_hash: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(
            "File Insights",
            "Inspect metadata, timestamps, Windows attributes, local previews, and on-demand SHA-256 hashes.",
        )
        btn_pick = QPushButton("Pick File...")
        btn_pick.setObjectName("PrimaryButton")
        btn_pick.setIcon(get_icon("inspect", "#FFFFFF", size=15))
        btn_pick.clicked.connect(self._pick_file)
        header.add_action(btn_pick)

        self.btn_open = QPushButton("Open File")
        self.btn_open.setEnabled(False)
        self.btn_open.clicked.connect(self._open_current)
        header.add_action(self.btn_open)

        self.btn_reveal = QPushButton("Reveal")
        self.btn_reveal.setEnabled(False)
        self.btn_reveal.clicked.connect(self._reveal_current)
        header.add_action(self.btn_reveal)
        layout.addWidget(header)

        self.banner = StatusBanner()
        layout.addWidget(self.banner)

        self.empty_state = EmptyStateWidget(
            "inspect",
            "Drop a file here or pick one to inspect",
            "Select any file from Explorer, Duplicate Finder, Large Files, or Search — or drag a file directly onto this window.",
            "Pick File",
        )
        self.empty_state.action_clicked.connect(self._pick_file)
        layout.addWidget(self.empty_state, 1)

        self.body_widget = QWidget()
        self.body_widget.setVisible(False)
        body = QHBoxLayout(self.body_widget)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(14)

        # Left column: metadata & SHA-256
        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        meta_card = GlassCard()
        meta_lay = QVBoxLayout(meta_card)
        meta_lay.setContentsMargins(18, 16, 18, 16)
        meta_lay.setSpacing(12)

        top_row = QHBoxLayout()
        self.name_lbl = QLabel("—")
        self.name_lbl.setStyleSheet("font-size: 17px; font-weight: 700; color: #F1F5F9;")
        self.name_lbl.setWordWrap(True)
        top_row.addWidget(self.name_lbl, 1)
        self.cat_badge = BadgePill("Others", "#64748B")
        top_row.addWidget(self.cat_badge)
        meta_lay.addLayout(top_row)

        form = QFormLayout()
        form.setVerticalSpacing(9)
        form.setHorizontalSpacing(14)

        self.val_ext = self._mono_lbl()
        self.val_mime = self._mono_lbl()
        self.val_size = self._mono_lbl()
        self.val_created = self._mono_lbl()
        self.val_modified = self._mono_lbl()
        self.val_accessed = self._mono_lbl()
        self.val_attrs = self._mono_lbl()
        self.val_path = QLineEdit()
        self.val_path.setReadOnly(True)
        self.val_path.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;")

        path_row = QHBoxLayout()
        path_row.addWidget(self.val_path, 1)
        btn_cp_path = QPushButton("Copy")
        btn_cp_path.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.val_path.text()))
        path_row.addWidget(btn_cp_path)

        form.addRow("Extension", self.val_ext)
        form.addRow("MIME Hint", self.val_mime)
        form.addRow("File Size", self.val_size)
        form.addRow("Created", self.val_created)
        form.addRow("Modified", self.val_modified)
        form.addRow("Accessed", self.val_accessed)
        form.addRow("Attributes", self.val_attrs)
        form.addRow("Absolute Path", path_row)
        meta_lay.addLayout(form)
        left_col.addWidget(meta_card)

        hash_card = GlassCard()
        h_lay = QVBoxLayout(hash_card)
        h_lay.setContentsMargins(18, 15, 18, 15)
        h_lay.setSpacing(10)

        h_head = QHBoxLayout()
        h_title = QLabel("SHA-256 Integrity Hash")
        h_title.setObjectName("CardTitle")
        h_head.addWidget(h_title)
        h_head.addStretch(1)
        self.btn_hash = QPushButton("Compute SHA-256")
        self.btn_hash.setObjectName("CyanButton")
        self.btn_hash.setIcon(get_icon("hash", "#22D3EE", size=14))
        self.btn_hash.clicked.connect(self._on_compute_hash)
        h_head.addWidget(self.btn_hash)
        h_lay.addLayout(h_head)

        hash_row = QHBoxLayout()
        self.hash_output = QLineEdit()
        self.hash_output.setReadOnly(True)
        self.hash_output.setPlaceholderText("Not calculated yet (computed on demand via streaming reads)")
        self.hash_output.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;")
        hash_row.addWidget(self.hash_output, 1)
        self.btn_copy_hash = QPushButton("Copy")
        self.btn_copy_hash.setEnabled(False)
        self.btn_copy_hash.clicked.connect(lambda: QGuiApplication.clipboard().setText(self._current_hash))
        hash_row.addWidget(self.btn_copy_hash)
        h_lay.addLayout(hash_row)

        verify_row = QHBoxLayout()
        self.expected_hash = QLineEdit()
        self.expected_hash.setPlaceholderText("Optional: paste expected SHA-256 to verify match...")
        self.expected_hash.textChanged.connect(self._update_verify_badge)
        verify_row.addWidget(self.expected_hash, 1)
        self.verify_lbl = QLabel("")
        self.verify_lbl.setMinimumWidth(86)
        self.verify_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        verify_row.addWidget(self.verify_lbl)
        h_lay.addLayout(verify_row)
        left_col.addWidget(hash_card)
        left_col.addStretch(1)
        body.addLayout(left_col, 3)

        # Right column: safe local preview
        preview_card = GlassCard()
        p_lay = QVBoxLayout(preview_card)
        p_lay.setContentsMargins(18, 16, 18, 16)
        p_lay.setSpacing(10)
        p_title = QLabel("Local Preview")
        p_title.setObjectName("CardTitle")
        p_lay.addWidget(p_title)

        self.text_preview = QPlainTextEdit()
        self.text_preview.setReadOnly(True)
        self.text_preview.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;"
        )
        p_lay.addWidget(self.text_preview, 1)

        self.image_preview = QLabel()
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setMinimumSize(240, 240)
        self.image_preview.setVisible(False)
        p_lay.addWidget(self.image_preview, 1)

        self.preview_note = QLabel("")
        self.preview_note.setObjectName("MutedLabel")
        p_lay.addWidget(self.preview_note)
        body.addWidget(preview_card, 2)

        layout.addWidget(self.body_widget, 1)

    def _mono_lbl(self) -> QLabel:
        lbl = QLabel("—")
        lbl.setObjectName("MonoLabel")
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return lbl

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # type: ignore[override]
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # type: ignore[override]
        urls = event.mimeData().urls()
        if urls:
            local = urls[0].toLocalFile()
            if local:
                self.load_path(local)

    def _pick_file(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(self, "Select File to Inspect")
        if chosen:
            self.load_path(chosen)

    def load_path(self, path: str) -> None:
        info = inspect_file(path, include_preview=True)
        if info.error:
            self.banner.show_message(f"Could not inspect file: {info.error}", "error")
            return

        self.banner.clear()
        self._current_path = info.path
        self._current_hash = ""
        self.empty_state.setVisible(False)
        self.body_widget.setVisible(True)
        self.btn_open.setEnabled(True)
        self.btn_reveal.setEnabled(True)
        self.btn_hash.setEnabled(not info.is_dir)
        self.btn_copy_hash.setEnabled(False)
        self.hash_output.clear()
        self.verify_lbl.setText("")

        self.name_lbl.setText(info.name)
        color = "#38BDF8" if info.is_dir else CATEGORY_COLORS.get(info.category, "#64748B")
        self.cat_badge.update_badge(info.category, color)

        self.val_ext.setText(info.extension or "—")
        self.val_mime.setText(info.mime_type)
        self.val_size.setText("Directory" if info.is_dir else format_bytes_exact(info.size))
        self.val_created.setText(format_timestamp(info.created_ts))
        self.val_modified.setText(format_timestamp(info.modified_ts))
        self.val_accessed.setText(format_timestamp(info.accessed_ts))
        self.val_attrs.setText(", ".join(info.attributes) if info.attributes else "Normal")
        self.val_path.setText(info.path)
        self.val_path.setCursorPosition(0)

        # Safe local preview
        self.text_preview.setVisible(False)
        self.image_preview.setVisible(False)
        self.image_preview.clear()
        if info.is_image and info.size <= MAX_IMAGE_PREVIEW_BYTES:
            pm = QPixmap(info.path)
            if not pm.isNull():
                scaled = pm.scaled(360, 320, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self.image_preview.setPixmap(scaled)
                self.image_preview.setVisible(True)
                self.preview_note.setText(f"Image dimensions: {pm.width()} × {pm.height()} px")
                return
        if info.text_preview is not None:
            self.text_preview.setPlainText(info.text_preview)
            self.text_preview.setVisible(True)
            self.preview_note.setText("Showing up to first 16 KB (read-only local preview).")
        else:
            self.text_preview.setPlainText("No inline preview available for this file type.")
            self.text_preview.setVisible(True)
            self.preview_note.setText("Binary or unsupported preview format.")

    def _on_compute_hash(self) -> None:
        if self._current_path:
            self.btn_hash.setEnabled(False)
            self.hash_output.setText("Computing SHA-256...")
            self.hash_requested.emit(self._current_path)

    def display_hash_result(self, payload: dict) -> None:
        if payload.get("path") != self._current_path:
            return
        self.btn_hash.setEnabled(True)
        if payload.get("cancelled"):
            self.hash_output.setText("Hash computation cancelled.")
            return
        digest = str(payload.get("sha256") or "")
        self._current_hash = digest
        self.hash_output.setText(digest)
        self.btn_copy_hash.setEnabled(bool(digest))
        self._update_verify_badge()

    def _update_verify_badge(self) -> None:
        expected = self.expected_hash.text().strip().lower()
        if not expected or not self._current_hash:
            self.verify_lbl.setText("")
            return
        if expected == self._current_hash.lower():
            self.verify_lbl.setText("MATCH")
            self.verify_lbl.setStyleSheet("color: #34D399; font-weight: 700;")
        else:
            self.verify_lbl.setText("MISMATCH")
            self.verify_lbl.setStyleSheet("color: #FB7185; font-weight: 700;")

    def _open_current(self) -> None:
        if self._current_path:
            open_file_native(Path(self._current_path))

    def _reveal_current(self) -> None:
        if self._current_path:
            reveal_in_explorer(Path(self._current_path))
