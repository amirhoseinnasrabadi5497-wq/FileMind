"""Confirmation and summary dialogs enforcing explicit user consent."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from filemind.utils.icons import render_pixmap


class ConfirmActionDialog(QDialog):
    """Styled confirmation dialog summarizing impacts before modifying or recycling files."""

    def __init__(
        self,
        title: str,
        summary: str,
        details: str = "",
        *,
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
        danger: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(460)
        self.setMaximumWidth(620)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(12)
        accent = "#FB7185" if danger else "#22D3EE"
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(38, 38)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            f"background: rgba({244 if danger else 34}, {63 if danger else 211}, {94 if danger else 238}, 30);"
            f"border: 1px solid {accent};"
            f"border-radius: 10px;"
        )
        icon_lbl.setPixmap(render_pixmap("warning" if danger else "shield", accent, size=19))
        head.addWidget(icon_lbl)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #F1F5F9;")
        head.addWidget(title_lbl, 1)
        root.addLayout(head)

        body = QLabel(summary)
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 13px; color: #CBD5E1;")
        root.addWidget(body)

        if details:
            box = QPlainTextEdit(details)
            box.setReadOnly(True)
            box.setMaximumHeight(160)
            box.setStyleSheet(
                "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px;"
            )
            root.addWidget(box)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton(cancel_text)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        confirm_btn = QPushButton(confirm_text)
        confirm_btn.setObjectName("DangerButton" if danger else "PrimaryButton")
        confirm_btn.setDefault(False)
        confirm_btn.clicked.connect(self.accept)
        btn_row.addWidget(confirm_btn)
        root.addLayout(btn_row)


def show_confirm_dialog(
    parent: QWidget | None,
    title: str,
    summary: str,
    details: str = "",
    *,
    confirm_text: str = "Confirm",
    danger: bool = False,
) -> bool:
    dlg = ConfirmActionDialog(
        title,
        summary,
        details,
        confirm_text=confirm_text,
        danger=danger,
        parent=parent,
    )
    return dlg.exec() == QDialog.DialogCode.Accepted
