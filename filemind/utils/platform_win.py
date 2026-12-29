"""Windows-native integration helpers (DWM dark titlebar, Recycle Bin, Explorer, disk stats)."""

from __future__ import annotations

import ctypes
import os
import stat
import subprocess
import sys
from ctypes import wintypes
from pathlib import Path

import psutil

from filemind.models.file_models import DiskStats


def is_windows() -> bool:
    return sys.platform == "win32"


def apply_dwm_dark_titlebar(hwnd: int, caption_rgb: tuple[int, int, int] = (10, 15, 26)) -> bool:
    """Enable Windows 10/11 dark title bar and optional custom caption color via DWM."""
    if not is_windows() or not hwnd:
        return False
    try:
        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1)
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Win10 20H1+ / Win11), 19 = older Win10
        res = dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(20),
            ctypes.byref(value),
            ctypes.sizeof(value),
        )
        if res != 0:
            res = dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd),
                ctypes.c_uint(19),
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
        # Windows 11 DWMWA_CAPTION_COLOR = 35 (COLORREF is 0x00BBGGRR)
        r, g, b = caption_rgb
        colorref = ctypes.c_uint32(r | (g << 8) | (b << 16))
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(35),
            ctypes.byref(colorref),
            ctypes.sizeof(colorref),
        )
        return res == 0
    except (OSError, AttributeError, ValueError):
        return False


def open_file_native(path: Path | str) -> None:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Path does not exist: {target}")
    if is_windows():
        os.startfile(str(target))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(target)])


def reveal_in_explorer(path: Path | str) -> None:
    target = Path(path)
    if not target.exists():
        if target.parent.exists():
            open_file_native(target.parent)
            return
        raise FileNotFoundError(f"Path does not exist: {target}")
    if is_windows():
        norm = os.path.normpath(str(target))
        if target.is_dir():
            os.startfile(norm)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["explorer.exe", f"/select,{norm}"])
    else:
        subprocess.Popen(["xdg-open", str(target if target.is_dir() else target.parent)])


def get_disk_stats_for_path(path: Path | str | None = None) -> DiskStats | None:
    """Return disk usage stats for the volume holding path (or D:/C: fallback)."""
    candidates: list[str] = []
    if path:
        resolved = Path(path).resolve(strict=False)
        anchor = resolved.anchor or str(resolved)
        candidates.append(anchor)
    else:
        cwd_anchor = Path.cwd().resolve().anchor
        if cwd_anchor:
            candidates.append(cwd_anchor)
        candidates.append("C:\\" if is_windows() else "/")

    for target in candidates:
        try:
            usage = psutil.disk_usage(target)
            return DiskStats(
                mount=target,
                total_bytes=int(usage.total),
                used_bytes=int(usage.used),
                free_bytes=int(usage.free),
                percent_used=float(usage.percent),
            )
        except OSError:
            continue
    return None


def get_available_drives() -> list[DiskStats]:
    drives: list[DiskStats] = []
    seen: set[str] = set()
    for part in psutil.disk_partitions(all=False):
        mount = part.mountpoint
        if mount in seen:
            continue
        if "cdrom" in part.opts.lower() and not mount:
            continue
        try:
            usage = psutil.disk_usage(mount)
        except OSError:
            continue
        seen.add(mount)
        drives.append(
            DiskStats(
                mount=mount,
                total_bytes=int(usage.total),
                used_bytes=int(usage.used),
                free_bytes=int(usage.free),
                percent_used=float(usage.percent),
            )
        )
    return drives


def get_file_attribute_labels(st: os.stat_result) -> list[str]:
    labels: list[str] = []
    attrs = getattr(st, "st_file_attributes", 0)
    if attrs:
        flags = (
            ("FILE_ATTRIBUTE_READONLY", "Read-Only"),
            ("FILE_ATTRIBUTE_HIDDEN", "Hidden"),
            ("FILE_ATTRIBUTE_SYSTEM", "System"),
            ("FILE_ATTRIBUTE_ARCHIVE", "Archive"),
            ("FILE_ATTRIBUTE_COMPRESSED", "Compressed"),
            ("FILE_ATTRIBUTE_ENCRYPTED", "Encrypted"),
            ("FILE_ATTRIBUTE_REPARSE_POINT", "Reparse Point"),
            ("FILE_ATTRIBUTE_TEMPORARY", "Temporary"),
            ("FILE_ATTRIBUTE_OFFLINE", "Offline"),
            ("FILE_ATTRIBUTE_SPARSE_FILE", "Sparse"),
        )
        for const_name, label in flags:
            flag_val = getattr(stat, const_name, 0)
            if flag_val and (attrs & flag_val):
                labels.append(label)
    else:
        if not (st.st_mode & stat.S_IWUSR):
            labels.append("Read-Only")
        if stat.S_ISLNK(st.st_mode):
            labels.append("Symlink")

    if not labels:
        labels.append("Normal")
    return labels


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", wintypes.WORD),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", wintypes.LPVOID),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


def send_to_recycle_bin(paths: list[Path]) -> tuple[bool, str]:
    """Send files to the Windows Recycle Bin safely; never permanently deletes."""
    if not is_windows():
        return False, "Recycle Bin integration is only available on Windows."
    valid = [os.path.normpath(str(p)) for p in paths if p.exists()]
    if not valid:
        return False, "None of the selected files exist."

    # Double-null terminated list required by SHFileOperationW
    p_from = "\0".join(valid) + "\0\0"
    FO_DELETE = 3
    FOF_SILENT = 0x0004
    FOF_NOCONFIRMATION = 0x0010
    FOF_ALLOWUNDO = 0x0040
    FOF_NOERRORUI = 0x0400

    op = _SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = FO_DELETE
    op.pFrom = p_from
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    op.fAnyOperationsAborted = False
    op.hNameMappings = None
    op.lpszProgressTitle = None

    try:
        res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    except OSError as exc:
        return False, f"SHFileOperationW failed: {exc}"

    if op.fAnyOperationsAborted:
        return False, "Operation was cancelled before completing."
    if res != 0:
        return False, f"Windows Recycle Bin returned error code {res}."
    return True, f"Moved {len(valid)} item(s) to the Recycle Bin."
