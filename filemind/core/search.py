"""Intelligent background search across local files."""

from __future__ import annotations

import fnmatch
import threading
from collections.abc import Callable
from pathlib import Path

from filemind.core.scanner import scan_directory
from filemind.models.file_models import FileEntry, SearchQuery


def parse_extensions(raw: str) -> tuple[str, ...]:
    """Parse comma/space separated extensions into normalized lowercase dotted tuples."""
    if not raw.strip():
        return ()
    tokens = [t.strip().lower() for t in raw.replace(";", ",").replace(" ", ",").split(",")]
    result: list[str] = []
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("*."):
            tok = tok[1:]
        elif not tok.startswith("."):
            tok = f".{tok}"
        if tok not in result:
            result.append(tok)
    return tuple(result)


def matches_query(entry: FileEntry, query: SearchQuery) -> bool:
    name_lower = entry.name.lower()

    text = query.text.strip().lower()
    if text:
        if query.use_wildcard or "*" in text or "?" in text:
            if not fnmatch.fnmatchcase(name_lower, text):
                return False
        elif text not in name_lower:
            return False

    if query.category and query.category != "All":
        if entry.category != query.category:
            return False

    if query.extensions:
        ext_lower = entry.extension.lower()
        if ext_lower not in query.extensions:
            return False

    if query.min_size is not None and entry.size < query.min_size:
        return False

    if query.max_size is not None and entry.size > query.max_size:
        return False

    if query.modified_after is not None and entry.modified_ts < query.modified_after:
        return False

    if query.modified_before is not None and entry.modified_ts > query.modified_before:
        return False

    return True


def search_files(
    root_path: Path | str,
    query: SearchQuery,
    *,
    files: list[FileEntry] | None = None,
    include_hidden: bool = True,
    follow_symlinks: bool = False,
    skip_system_dirs: bool = True,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> tuple[list[FileEntry], list[str], bool]:
    """Filter files against query criteria, scanning root_path if cached files are absent."""
    errors: list[str] = []
    if files is None:
        scan = scan_directory(
            root_path,
            include_hidden=include_hidden,
            follow_symlinks=follow_symlinks,
            skip_system_dirs=skip_system_dirs,
            cancel_event=cancel_event,
            progress_cb=progress_cb,
        )
        errors.extend(scan.errors)
        if scan.cancelled:
            return [], errors, True
        source = scan.files
    else:
        source = files

    matches: list[FileEntry] = []
    total = len(source)
    for idx, fe in enumerate(source, start=1):
        if cancel_event and cancel_event.is_set():
            return matches, errors, True
        if progress_cb and idx % 500 == 0:
            progress_cb(idx, total, f"Searching {idx:,}/{total:,}...")
        if matches_query(fe, query):
            matches.append(fe)

    matches.sort(key=lambda f: f.name.lower())
    if progress_cb:
        progress_cb(total, total, f"Found {len(matches):,} match(es)")
    return matches, errors, False
