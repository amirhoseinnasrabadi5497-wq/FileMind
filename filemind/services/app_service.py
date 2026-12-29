"""Central application service owning database repositories, session state, and logs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from filemind.config import AppPaths, get_app_paths
from filemind.constants import DEFAULT_SETTINGS
from filemind.database import ActivityRepository, Database, OrganizationRepository, SettingsRepository
from filemind.logging_setup import configure_logging, get_logger
from filemind.models.file_models import ScanResult


class AppService:
    def __init__(self, paths: AppPaths | None = None) -> None:
        self.paths = paths or get_app_paths()
        self.logger = configure_logging(self.paths.log_path)
        self.db = Database(self.paths.db_path)
        self.settings = SettingsRepository(self.db)
        self.activity = ActivityRepository(self.db)
        self.organizations = OrganizationRepository(self.db)

        self.current_root: str = ""
        self.last_scan: ScanResult | None = None
        self.logger.info("FileMind started | data_dir=%s | db=%s", self.paths.data_dir, self.paths.db_path)

    def get_settings(self) -> dict[str, Any]:
        return self.settings.get_all()

    def get_setting(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default if default is not None else DEFAULT_SETTINGS.get(key))

    def save_settings(self, updates: dict[str, Any]) -> None:
        self.settings.set_many(updates)
        self.logger.info("Settings updated: %s", ", ".join(sorted(updates.keys())))

    def record_scan(self, result: ScanResult) -> None:
        self.current_root = result.root_path
        self.last_scan = result
        status = "CANCELLED" if result.cancelled else ("WARNING" if result.errors else "SUCCESS")
        summary = (
            f"Scanned {result.total_files:,} files in {result.total_folders:,} folders "
            f"({result.duration_seconds:.2f}s)"
        )
        if result.cancelled:
            summary = f"Scan cancelled after {result.total_files:,} files"
        self.activity.log(
            "SCAN",
            status,
            summary,
            root_path=result.root_path,
            details={
                "total_files": result.total_files,
                "total_folders": result.total_folders,
                "total_size_bytes": result.total_size,
                "skipped_symlinks": result.skipped_symlinks,
                "skipped_system_dirs": result.skipped_system_dirs,
                "error_count": len(result.errors),
                "sample_errors": result.errors[:10],
                "duration_seconds": round(result.duration_seconds, 3),
            },
        )
        if not result.cancelled:
            self.activity.upsert_recent_root(result.root_path, result.total_files, result.total_size)
            self.settings.set("last_root", result.root_path)
        self.logger.info("SCAN %s | %s | %s", status, result.root_path, summary)

    def invalidate_scan_cache(self, root_path: str = "") -> None:
        if not root_path or (
            self.last_scan and Path(self.last_scan.root_path) == Path(root_path)
        ):
            self.last_scan = None

    def close(self) -> None:
        get_logger("service").info("Shutting down FileMind service")
        self.db.close()
