"""FileMind Windows desktop entrypoint."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from filemind.constants import APP_NAME, APP_ORGANIZATION, APP_VERSION
from filemind.services.app_service import AppService
from filemind.ui.main_window import MainWindow


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FileMind.Desktop.1")
        except (OSError, AttributeError):
            pass


def create_app() -> tuple[QApplication, MainWindow]:
    _set_windows_app_id()
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(APP_ORGANIZATION)
    app.setFont(QFont("Segoe UI", 10))

    service = AppService()
    ico_path = service.paths.assets_dir / "icons" / "filemind.ico"
    if ico_path.exists():
        app.setWindowIcon(QIcon(str(ico_path)))

    window = MainWindow(service)
    return app, window


def main() -> int:
    app, window = create_app()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
