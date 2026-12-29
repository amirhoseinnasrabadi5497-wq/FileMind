"""Integration tests for background QRunnable workers on QThreadPool."""

from pathlib import Path

from PySide6.QtCore import QEventLoop, QThreadPool, QTimer

from filemind.models.file_models import SearchQuery
from filemind.workers import (
    DuplicateWorker,
    HashWorker,
    OrganizePreviewWorker,
    ScanWorker,
    SearchWorker,
)


def _run_worker(qapp, worker, timeout_ms: int = 8000):
    holder = {}
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)

    def _on_ok(res):
        holder["result"] = res
        loop.quit()

    def _on_err(msg):
        holder["error"] = msg
        loop.quit()

    worker.signals.finished.connect(_on_ok)
    worker.signals.error.connect(_on_err)
    QThreadPool.globalInstance().start(worker)
    timer.start(timeout_ms)
    loop.exec()
    assert "error" not in holder, holder.get("error")
    assert "result" in holder, "Worker timed out"
    return holder["result"]


def test_workers_end_to_end(qapp, sample_tree: Path) -> None:
    scan_res = _run_worker(qapp, ScanWorker(str(sample_tree)))
    assert scan_res.total_files == 13

    dup_res = _run_worker(qapp, DuplicateWorker(str(sample_tree), files=scan_res.files))
    assert len(dup_res.groups) == 1

    plan, errs = _run_worker(qapp, OrganizePreviewWorker(str(sample_tree)))
    assert not errs and len(plan) >= 8

    matches, s_errs, cancelled = _run_worker(
        qapp, SearchWorker(str(sample_tree), SearchQuery(text="report"), files=scan_res.files)
    )
    assert not s_errs and not cancelled and len(matches) == 1

    hash_res = _run_worker(qapp, HashWorker(str(sample_tree / "script.py")))
    assert hash_res["cancelled"] is False and len(hash_res["sha256"]) == 64
