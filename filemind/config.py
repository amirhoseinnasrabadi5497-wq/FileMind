"""Runtime paths and portable data directory resolution."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from filemind.constants import APP_NAME


def _app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _resolve_data_dir() -> Path:
    override = os.environ.get("FILEMIND_DATA_DIR")
    if override:
        path = Path(override).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    # Portable data folder beside the app keeps runtime data off C: when installed on D:
    portable_dir = _app_base_dir() / "data"
    try:
        portable_dir.mkdir(parents=True, exist_ok=True)
        probe = portable_dir / ".write_probe"
        probe.write_text("", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return portable_dir
    except OSError:
        local_appdata = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        fallback = local_appdata / APP_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


@dataclass(frozen=True)
class AppPaths:
    base_dir: Path
    data_dir: Path
    db_path: Path
    logs_dir: Path
    log_path: Path
    assets_dir: Path


def get_app_paths() -> AppPaths:
    base_dir = _app_base_dir()
    data_dir = _resolve_data_dir()
    logs_dir = data_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        assets_dir = Path(meipass) / "assets" if meipass else base_dir / "assets"
    else:
        assets_dir = base_dir / "assets"

    return AppPaths(
        base_dir=base_dir,
        data_dir=data_dir,
        db_path=data_dir / "filemind.sqlite3",
        logs_dir=logs_dir,
        log_path=logs_dir / "filemind.log",
        assets_dir=assets_dir,
    )
