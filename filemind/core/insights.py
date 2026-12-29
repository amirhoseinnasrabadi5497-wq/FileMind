"""Detailed local file metadata, attribute decoding, safe preview, and optional SHA-256."""

from __future__ import annotations

import mimetypes
import os
import stat
from pathlib import Path

from filemind.constants import MAX_TEXT_PREVIEW_BYTES
from filemind.core.classifier import classify_filename, normalize_extension
from filemind.models.file_models import FileInsights
from filemind.utils.platform_win import get_file_attribute_labels
from filemind.utils.safety import is_reparse_or_symlink_stat

_TEXT_EXTENSIONS = frozenset({
    ".txt", ".md", ".log", ".csv", ".tsv", ".json", ".jsonl", ".xml",
    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env", ".py",
    ".js", ".ts", ".tsx", ".jsx", ".html", ".htm", ".css", ".scss",
    ".c", ".h", ".cpp", ".hpp", ".cs", ".java", ".go", ".rs", ".rb",
    ".php", ".sql", ".sh", ".ps1", ".bat", ".cmd", ".svg",
})

_IMAGE_EXTENSIONS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".ico", ".tiff", ".tif",
})


def _read_text_preview(path: Path) -> str | None:
    try:
        with open(path, "rb") as fh:
            sample = fh.read(MAX_TEXT_PREVIEW_BYTES)
        if b"\x00" in sample[:1024]:
            return None
        try:
            return sample.decode("utf-8")
        except UnicodeDecodeError:
            return sample.decode("latin-1", errors="replace")
    except OSError:
        return None


def inspect_file(path: Path | str, *, include_preview: bool = True) -> FileInsights:
    """Gather local filesystem metadata without computing expensive hashes."""
    target = Path(path).resolve(strict=False)
    name = target.name or str(target)
    ext = normalize_extension(name)
    category = classify_filename(name)
    mime_type, _ = mimetypes.guess_type(str(target))

    try:
        st = os.lstat(target)
    except OSError as exc:
        return FileInsights(
            path=str(target),
            name=name,
            extension=ext,
            category=category,
            mime_type=mime_type or "Unknown",
            size=0,
            created_ts=0.0,
            modified_ts=0.0,
            accessed_ts=0.0,
            error=str(exc),
        )

    is_dir = stat.S_ISDIR(st.st_mode)
    is_link = is_reparse_or_symlink_stat(st)
    birthtime = getattr(st, "st_birthtime", None)
    created_ts = float(birthtime if birthtime is not None else st.st_ctime)
    attrs = get_file_attribute_labels(st)

    text_preview: str | None = None
    is_image = False
    if include_preview and not is_dir and not is_link:
        if ext in _IMAGE_EXTENSIONS:
            is_image = True
        elif ext in _TEXT_EXTENSIONS or (mime_type and mime_type.startswith("text/")):
            text_preview = _read_text_preview(target)

    return FileInsights(
        path=str(target),
        name=name,
        extension=ext if not is_dir else "",
        category="Folder" if is_dir else category,
        mime_type="Directory" if is_dir else (mime_type or "application/octet-stream"),
        size=0 if is_dir else int(st.st_size),
        created_ts=created_ts,
        modified_ts=float(st.st_mtime),
        accessed_ts=float(st.st_atime),
        attributes=attrs,
        is_dir=is_dir,
        is_symlink=is_link,
        sha256=None,
        text_preview=text_preview,
        is_image=is_image,
    )
