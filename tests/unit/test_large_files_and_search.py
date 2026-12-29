"""Unit tests for large files analyzer and intelligent search."""

from pathlib import Path

from filemind.core.large_files import analyze_large_files
from filemind.core.search import parse_extensions, search_files
from filemind.models.file_models import SearchQuery


def test_large_files_ranking_and_limit(sample_tree: Path) -> None:
    top, total, errors = analyze_large_files(sample_tree, limit=3)
    assert not errors
    assert len(top) == 3
    assert top[0].size >= top[1].size >= top[2].size
    assert total >= sum(f.size for f in top)

    big_only, _, _ = analyze_large_files(sample_tree, min_size_bytes=2000)
    assert all(f.size >= 2000 for f in big_only)


def test_search_filters(sample_tree: Path) -> None:
    assert parse_extensions("pdf, *.JPG; png") == (".pdf", ".jpg", ".png")

    matches, errors, cancelled = search_files(
        sample_tree,
        SearchQuery(text="COPY", category="Documents"),
    )
    assert not errors and not cancelled
    assert sorted(m.name for m in matches) == ["copy1.txt", "copy2.txt"]

    wildcard, _, _ = search_files(
        sample_tree,
        SearchQuery(text="*.py", use_wildcard=True),
    )
    assert [m.name for m in wildcard] == ["script.py"]

    by_ext, _, _ = search_files(
        sample_tree,
        SearchQuery(extensions=(".mp4", ".mp3")),
    )
    assert sorted(m.name for m in by_ext) == ["clip.mp4", "song.mp3"]

    by_size, _, _ = search_files(
        sample_tree,
        SearchQuery(min_size=1000, max_size=2500),
    )
    assert all(1000 <= m.size <= 2500 for m in by_size)
