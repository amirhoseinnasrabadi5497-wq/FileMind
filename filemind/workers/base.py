"""Reusable cancellable QRunnable worker base with Qt signals."""

from __future__ import annotations

import threading
import traceback
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Signal

from filemind.logging_setup import get_logger


class WorkerSignals(QObject):
    progress = Signal(int, int, str)  # current, total (0 = indeterminate), message
    finished = Signal(object)         # task result payload
    error = Signal(str)               # formatted error message


class BaseWorker(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.signals = WorkerSignals()
        self.cancel_event = threading.Event()
        self.setAutoDelete(True)

    def cancel(self) -> None:
        self.cancel_event.set()

    def is_cancelled(self) -> bool:
        return self.cancel_event.is_set()

    def report_progress(self, current: int, total: int, message: str) -> None:
        self.signals.progress.emit(current, total, message)

    def execute(self) -> Any:
        raise NotImplementedError

    def run(self) -> None:
        try:
            result = self.execute()
        except Exception as exc:
            get_logger("worker").exception("Unhandled worker exception: %s", exc)
            tb = traceback.format_exc(limit=3)
            self.signals.error.emit(f"{exc}\n{tb}")
            return
        self.signals.finished.emit(result)
