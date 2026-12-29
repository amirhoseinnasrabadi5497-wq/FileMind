"""Top bar displaying active root directory, quick search, and scan trigger."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from filemind.utils.icons import get_icon


class HeaderBar(QFrame):
    choose_root_clicked = Signal()
    rescan_clicked = Signal()
    cancel_clicked = Signal()
    quick_search_submitted = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("HeaderBar")
        self.setFixedHeight(62)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(10)

        self.choose_btn = QPushButton("Select Folder")
        self.choose_btn.setFixedHeight(36)
        self.choose_btn.setIcon(get_icon("folder_open", "#E8EEF7", size=16))
        self.choose_btn.setIconSize(QSize(16, 16))
        self.choose_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.choose_btn.clicked.connect(self.choose_root_clicked.emit)
        layout.addWidget(self.choose_btn)

        self.root_pill = QLabel("No folder selected")
        self.root_pill.setObjectName("RootPill")
        self.root_pill.setFixedHeight(36)
        self.root_pill.setMinimumWidth(180)
        self.root_pill.setMaximumWidth(480)
        self.root_pill.setToolTip("Currently active root folder")
        layout.addWidget(self.root_pill, 1)

        self.search_input = QLineEdit()
        self.search_input.setFixedHeight(36)
        self.search_input.setPlaceholderText("Quick search files... (Ctrl+K)")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedWidth(250)
        self.search_input.returnPressed.connect(
            lambda: self.quick_search_submitted.emit(self.search_input.text())
        )
        layout.addWidget(self.search_input)

        self.scan_btn = QPushButton("Scan Folder")
        self.scan_btn.setObjectName("PrimaryButton")
        self.scan_btn.setFixedHeight(36)
        self.scan_btn.setIcon(get_icon("refresh", "#FFFFFF", size=15))
        self.scan_btn.setIconSize(QSize(15, 15))
        self.scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_btn.setEnabled(False)
        self.scan_btn.clicked.connect(self.rescan_clicked.emit)
        layout.addWidget(self.scan_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.setFixedHeight(36)
        self.cancel_btn.setIcon(get_icon("stop", "#FDA4AF", size=14))
        self.cancel_btn.setIconSize(QSize(14, 14))
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_clicked.emit)
        layout.addWidget(self.cancel_btn)

    def set_root_path(self, path: str) -> None:
        if not path:
            self.root_pill.setText("No folder selected")
            self.root_pill.setToolTip("Select a local folder to start working with FileMind")
            self.scan_btn.setEnabled(False)
        else:
            display = path if len(path) <= 58 else f"...{path[-55:]}"
            self.root_pill.setText(display)
            self.root_pill.setToolTip(path)
            self.scan_btn.setEnabled(True)

    def set_busy(self, busy: bool) -> None:
        self.scan_btn.setVisible(not busy)
        self.cancel_btn.setVisible(busy)
        self.choose_btn.setEnabled(not busy)
