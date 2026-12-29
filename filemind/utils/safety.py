"""Filesystem safety guards: root containment, system path blocking, symlink checks, collisions."""

from __future__ import annotations

import os
import stat
from pathlib import Path

FILE_ATTRIBUTE_HIDDEN = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0x00000002)
FILE_ATTRIBUTE_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x00000400)

_SYSTEM_ROOT_NAMES = frozenset({
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
    "$recycle.bin",
    "system volume information",
    "recovery",
    "boot",
    "efi",
    "perflogs",
    "msocache",
    "config.msi",
})

_SKIP_DIR_NAMES_LOWER = frozenset({
    "$recycle.bin",
    "system volume information",
    "config.msi",
})


class SafetyError(RuntimeError):
    """Raised when a filesystem operation violates a FileMind safety invariant."""


def normalize_key(path: Path | str) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def is_within_root(path: Path | str, root: Path | str) -> bool:
    """Return True when path resolves inside or equal to root (case-insensitive on Windows)."""
    try:
        resolved_path = Path(os.path.normcase(str(Path(path).resolve(strict=False))))
        resolved_root = Path(os.path.normcase(str(Path(root).resolve(strict=False))))
        return resolved_path.is_relative_to(resolved_root)
    except (OSError, ValueError):
        return False


def is_drive_root(path: Path | str) -> bool:
    p = Path(path).resolve(strict=False)
    return p.parent == p


def is_protected_system_path(path: Path | str) -> tuple[bool, str]:
    """Identify Windows system locations and bare drive roots unsafe for bulk modification."""
    p = Path(path).resolve(strict=False)
    if p.parent == p:
        return True, f"Drive root '{p}' is protected from bulk file modification."

    parts = p.parts
    # parts[0] is drive anchor on Windows (e.g. 'C:\\')
    if len(parts) >= 2:
        top = parts[1].lower()
        if top in _SYSTEM_ROOT_NAMES:
            return True, f"System folder '{parts[0]}{parts[1]}' is protected."

    sys_root = os.environ.get("SystemRoot")
    if sys_root and is_within_root(p, Path(sys_root)):
        return True, f"Path is inside Windows SystemRoot '{sys_root}'."

    return False, ""


def is_skip_system_dirname(name: str) -> bool:
    return name.lower() in _SKIP_DIR_NAMES_LOWER


def is_reparse_or_symlink_stat(st: os.stat_result) -> bool:
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)


def is_symlink_or_junction(path: Path | str) -> bool:
    """Check whether path is a symlink or Windows NTFS junction without following it."""
    try:
        is_junction = getattr(os.path, "isjunction", None)
        if is_junction and is_junction(path):
            return True
        st = os.lstat(path)
        return is_reparse_or_symlink_stat(st)
    except OSError:
        return False


def is_hidden_stat(name: str, st: os.stat_result) -> bool:
    attrs = getattr(st, "st_file_attributes", 0)
    if attrs and (attrs & FILE_ATTRIBUTE_HIDDEN):
        return True
    return name.startswith(".")


def make_unique_path(dest: Path, reserved: set[str] | None = None) -> tuple[Path, bool]:
    """Return a non-colliding destination path and whether renaming was required."""
    key = normalize_key(dest)
    if not dest.exists() and (reserved is None or key not in reserved):
        if reserved is not None:
            reserved.add(key)
        return dest, False

    stem = dest.stem
    suffix = dest.suffix
    parent = dest.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        cand_key = normalize_key(candidate)
        if not candidate.exists() and (reserved is None or cand_key not in reserved):
            if reserved is not None:
                reserved.add(cand_key)
            return candidate, True
        counter += 1


def validate_safe_move(
    source: Path,
    destination: Path,
    root: Path,
    *,
    allow_symlink: bool = False,
) -> None:
    """Enforce containment, non-overwrite, symlink, and system-folder guards before moving."""
    if not is_within_root(source, root):
        raise SafetyError(f"Source is outside the selected root: {source}")
    if not is_within_root(destination, root):
        raise SafetyError(f"Destination is outside the selected root: {destination}")

    protected_src, reason_src = is_protected_system_path(source)
    if protected_src:
        raise SafetyError(reason_src)
    protected_dst, reason_dst = is_protected_system_path(destination)
    if protected_dst:
        raise SafetyError(reason_dst)

    if not allow_symlink and is_symlink_or_junction(source):
        raise SafetyError(f"Refusing to move symlink or junction: {source}")
    if not source.exists():
        raise SafetyError(f"Source file no longer exists: {source}")
    if source.is_dir():
        raise SafetyError(f"Expected file, got directory: {source}")
    if destination.exists():
        raise SafetyError(f"Refusing to overwrite existing destination: {destination}")
