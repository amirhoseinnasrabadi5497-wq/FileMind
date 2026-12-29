"""Application-wide constants, categories, and defaults."""

from __future__ import annotations

APP_NAME = "FileMind"
APP_VERSION = "1.0.0"
APP_TAGLINE = "Local File Intelligence & Organization"
APP_ORGANIZATION = "FileMind"

CATEGORIES: tuple[str, ...] = (
    "Images",
    "Documents",
    "Videos",
    "Audio",
    "Archives",
    "Code",
    "Installers",
    "Others",
)

CATEGORY_COLORS: dict[str, str] = {
    "Images": "#22D3EE",      # Cyan
    "Documents": "#2F81F7",   # Electric blue
    "Videos": "#60A5FA",      # Sky blue
    "Audio": "#14B8A6",       # Teal
    "Archives": "#F59E0B",    # Amber
    "Code": "#34D399",        # Crisp emerald
    "Installers": "#FB7185",  # Muted coral
    "Others": "#64748B",      # Slate
}

HASH_CHUNK_SIZE = 1024 * 1024          # 1 MiB streaming buffer
PARTIAL_HASH_BYTES = 64 * 1024         # 64 KiB head/tail sample
PARTIAL_HASH_THRESHOLD = 256 * 1024    # Use partial hash above 256 KiB
MAX_TEXT_PREVIEW_BYTES = 16 * 1024     # Safe text preview cap in File Insights
MAX_IMAGE_PREVIEW_BYTES = 20 * 1024 * 1024
LARGE_SCAN_WARNING_COUNT = 50_000

DEFAULT_SETTINGS: dict[str, object] = {
    "theme": "midnight_glass",
    "follow_symlinks": False,
    "include_hidden": True,
    "skip_system_dirs": True,
    "min_duplicate_size_bytes": 1,
    "reduced_motion": False,
    "confirm_large_scan": True,
    "confirm_clear_history": True,
    "default_root": "",
    "last_root": "",
}

THEMES: dict[str, str] = {
    "midnight_glass": "Midnight Glass",
    "obsidian_slate": "Obsidian Slate",
    "deep_carbon": "Deep Carbon",
}

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("dashboard", "Dashboard", "dashboard"),
    ("explorer", "Explorer", "folder"),
    ("organizer", "Smart Organizer", "organize"),
    ("duplicates", "Duplicates", "duplicates"),
    ("large_files", "Large Files", "bars"),
    ("search", "Search", "search"),
    ("insights", "File Insights", "inspect"),
    ("history", "History", "history"),
    ("settings", "Settings", "settings"),
)
