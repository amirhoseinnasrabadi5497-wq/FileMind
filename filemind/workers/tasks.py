"""Concrete background workers for scanning, hashing, organizing, searching, and analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from filemind.core.duplicates import find_duplicates
from filemind.core.hasher import HashCancelledError, compute_sha256
from filemind.core.large_files import analyze_large_files
from filemind.core.organizer import (
    build_organization_plan,
    execute_organization_plan,
    undo_organization_items,
)
from filemind.core.scanner import scan_directory
from filemind.core.search import search_files
from filemind.models.file_models import (
    FileEntry,
    OrganizationItemResult,
    OrganizationPlanItem,
    SearchQuery,
)
from filemind.workers.base import BaseWorker


class ScanWorker(BaseWorker):
    def __init__(
        self,
        root_path: str,
        *,
        include_hidden: bool = True,
        follow_symlinks: bool = False,
        skip_system_dirs: bool = True,
    ) -> None:
        super().__init__()
        self.root_path = root_path
        self.include_hidden = include_hidden
        self.follow_symlinks = follow_symlinks
        self.skip_system_dirs = skip_system_dirs

    def execute(self) -> Any:
        return scan_directory(
            self.root_path,
            include_hidden=self.include_hidden,
            follow_symlinks=self.follow_symlinks,
            skip_system_dirs=self.skip_system_dirs,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class DuplicateWorker(BaseWorker):
    def __init__(
        self,
        root_path: str,
        *,
        files: list[FileEntry] | None = None,
        min_size_bytes: int = 1,
        include_hidden: bool = True,
        follow_symlinks: bool = False,
        skip_system_dirs: bool = True,
    ) -> None:
        super().__init__()
        self.root_path = root_path
        self.files = files
        self.min_size_bytes = min_size_bytes
        self.include_hidden = include_hidden
        self.follow_symlinks = follow_symlinks
        self.skip_system_dirs = skip_system_dirs

    def execute(self) -> Any:
        return find_duplicates(
            self.root_path,
            files=self.files,
            min_size_bytes=self.min_size_bytes,
            include_hidden=self.include_hidden,
            follow_symlinks=self.follow_symlinks,
            skip_system_dirs=self.skip_system_dirs,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class OrganizePreviewWorker(BaseWorker):
    def __init__(
        self,
        root_path: str,
        *,
        recursive: bool = False,
        include_hidden: bool = False,
    ) -> None:
        super().__init__()
        self.root_path = root_path
        self.recursive = recursive
        self.include_hidden = include_hidden

    def execute(self) -> Any:
        return build_organization_plan(
            self.root_path,
            recursive=self.recursive,
            include_hidden=self.include_hidden,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class OrganizeExecuteWorker(BaseWorker):
    def __init__(self, root_path: str, items: list[OrganizationPlanItem]) -> None:
        super().__init__()
        self.root_path = root_path
        self.items = items

    def execute(self) -> Any:
        return execute_organization_plan(
            self.root_path,
            self.items,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class UndoOrganizeWorker(BaseWorker):
    def __init__(self, root_path: str, moved_items: list[OrganizationItemResult]) -> None:
        super().__init__()
        self.root_path = root_path
        self.moved_items = moved_items

    def execute(self) -> Any:
        return undo_organization_items(
            self.root_path,
            self.moved_items,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class LargeFilesWorker(BaseWorker):
    def __init__(
        self,
        root_path: str,
        *,
        files: list[FileEntry] | None = None,
        min_size_bytes: int = 0,
        limit: int | None = 100,
        include_hidden: bool = True,
        follow_symlinks: bool = False,
        skip_system_dirs: bool = True,
    ) -> None:
        super().__init__()
        self.root_path = root_path
        self.files = files
        self.min_size_bytes = min_size_bytes
        self.limit = limit
        self.include_hidden = include_hidden
        self.follow_symlinks = follow_symlinks
        self.skip_system_dirs = skip_system_dirs

    def execute(self) -> Any:
        return analyze_large_files(
            self.root_path,
            files=self.files,
            min_size_bytes=self.min_size_bytes,
            limit=self.limit,
            include_hidden=self.include_hidden,
            follow_symlinks=self.follow_symlinks,
            skip_system_dirs=self.skip_system_dirs,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class SearchWorker(BaseWorker):
    def __init__(
        self,
        root_path: str,
        query: SearchQuery,
        *,
        files: list[FileEntry] | None = None,
        include_hidden: bool = True,
        follow_symlinks: bool = False,
        skip_system_dirs: bool = True,
    ) -> None:
        super().__init__()
        self.root_path = root_path
        self.query = query
        self.files = files
        self.include_hidden = include_hidden
        self.follow_symlinks = follow_symlinks
        self.skip_system_dirs = skip_system_dirs

    def execute(self) -> Any:
        return search_files(
            self.root_path,
            self.query,
            files=self.files,
            include_hidden=self.include_hidden,
            follow_symlinks=self.follow_symlinks,
            skip_system_dirs=self.skip_system_dirs,
            cancel_event=self.cancel_event,
            progress_cb=self.report_progress,
        )


class HashWorker(BaseWorker):
    def __init__(self, file_path: str) -> None:
        super().__init__()
        self.file_path = file_path

    def execute(self) -> Any:
        path = Path(self.file_path)

        def _on_prog(done: int, total: int) -> None:
            pct = int(done * 100 / total) if total > 0 else 0
            self.report_progress(pct, 100, f"Hashing... {pct}%")

        try:
            digest = compute_sha256(path, cancel_event=self.cancel_event, progress_cb=_on_prog)
            return {"path": str(path), "sha256": digest, "cancelled": False}
        except HashCancelledError:
            return {"path": str(path), "sha256": None, "cancelled": True}
