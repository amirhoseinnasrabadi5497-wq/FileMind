"""Formatting helpers for sizes, timestamps, counts, and CSV exports."""

from __future__ import annotations

from datetime import datetime


_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")


def format_bytes(num_bytes: int | float) -> str:
    value = float(max(0, num_bytes))
    if value < 1024:
        return f"{int(value)} B"
    for unit in _SIZE_UNITS[1:]:
        value /= 1024.0
        if value < 1024.0 or unit == _SIZE_UNITS[-1]:
            return f"{value:.2f} {unit}" if value < 10 else f"{value:.1f} {unit}"
    return f"{value:.1f} PB"


def format_bytes_exact(num_bytes: int) -> str:
    return f"{format_bytes(num_bytes)} ({num_bytes:,} bytes)"


def format_timestamp(ts: float | None) -> str:
    if not ts or ts <= 0:
        return "—"
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except (OSError, OverflowError, ValueError):
        return "—"


def format_date_short(ts: float | None) -> str:
    if not ts or ts <= 0:
        return "—"
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    except (OSError, OverflowError, ValueError):
        return "—"


def format_duration(seconds: float) -> str:
    if seconds < 1.0:
        return f"{seconds * 1000:.0f} ms"
    if seconds < 60.0:
        return f"{seconds:.2f} s"
    minutes, rem = divmod(int(seconds), 60)
    return f"{minutes}m {rem}s"


def format_number(value: int) -> str:
    return f"{value:,}"


def parse_size_input(value: float, unit: str) -> int:
    multipliers = {
        "B": 1,
        "KB": 1024,
        "MB": 1024 ** 2,
        "GB": 1024 ** 3,
    }
    mult = multipliers.get(unit.upper(), 1)
    return max(0, int(value * mult))
