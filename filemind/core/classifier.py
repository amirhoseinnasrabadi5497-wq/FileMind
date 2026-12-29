"""Rule-based local file categorization into the eight standard FileMind categories."""

from __future__ import annotations

from pathlib import Path

CATEGORY_EXTENSIONS: dict[str, frozenset[str]] = {
    "Images": frozenset({
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".tif",
        ".svg", ".ico", ".heic", ".heif", ".raw", ".cr2", ".nef", ".arw",
        ".psd", ".ai", ".avif", ".jfif",
    }),
    "Documents": frozenset({
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".xlsm", ".ppt", ".pptx",
        ".txt", ".md", ".rtf", ".odt", ".ods", ".odp", ".csv", ".tsv",
        ".epub", ".pages", ".numbers", ".key", ".tex", ".log",
    }),
    "Videos": frozenset({
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
        ".mpg", ".mpeg", ".3gp", ".ts", ".vob", ".ogv", ".m2ts",
    }),
    "Audio": frozenset({
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".opus", ".m4a", ".wma",
        ".aiff", ".alac", ".mid", ".midi", ".amr",
    }),
    "Archives": frozenset({
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".zst",
        ".tgz", ".tbz2", ".iso", ".cab", ".lz4", ".tar.gz",
    }),
    "Code": frozenset({
        ".py", ".pyw", ".pyi", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
        ".html", ".htm", ".css", ".scss", ".sass", ".less", ".json", ".jsonl",
        ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env",
        ".c", ".h", ".cpp", ".hpp", ".cc", ".cs", ".java", ".kt", ".kts",
        ".go", ".rs", ".rb", ".php", ".swift", ".sql", ".sh", ".bash",
        ".ps1", ".psm1", ".bat", ".cmd", ".vue", ".svelte", ".dart", ".lua",
        ".r", ".pl", ".gradle", ".dockerfile",
    }),
    "Installers": frozenset({
        ".exe", ".msi", ".msix", ".msixbundle", ".appx", ".appxbundle",
        ".dmg", ".pkg", ".deb", ".rpm", ".apk", ".aab", ".xapk", ".msp",
    }),
}

_EXT_TO_CATEGORY: dict[str, str] = {
    ext: cat for cat, exts in CATEGORY_EXTENSIONS.items() for ext in exts
}

_SPECIAL_FILENAMES: dict[str, str] = {
    "dockerfile": "Code",
    "makefile": "Code",
    "cmakelists.txt": "Code",
    ".gitignore": "Code",
    ".gitattributes": "Code",
    ".editorconfig": "Code",
    "readme": "Documents",
    "license": "Documents",
}


def classify_filename(name: str) -> str:
    """Return one of the 8 FileMind categories for a filename or path string."""
    lower_name = name.lower()
    if lower_name in _SPECIAL_FILENAMES:
        return _SPECIAL_FILENAMES[lower_name]
    if lower_name.endswith(".tar.gz"):
        return "Archives"
    ext = Path(lower_name).suffix
    return _EXT_TO_CATEGORY.get(ext, "Others")


def normalize_extension(path_or_name: str) -> str:
    lower_name = Path(path_or_name).name.lower()
    if lower_name.endswith(".tar.gz"):
        return ".tar.gz"
    return Path(lower_name).suffix
