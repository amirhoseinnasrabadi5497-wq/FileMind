"""Unit tests for formatting helpers."""

from filemind.utils.formatting import (
    format_bytes,
    format_bytes_exact,
    format_duration,
    parse_size_input,
)


def test_format_bytes() -> None:
    assert format_bytes(0) == "0 B"
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.00 KB"
    assert format_bytes(1024 * 1024 * 25) == "25.0 MB"
    assert "bytes" in format_bytes_exact(2048)


def test_parse_size_and_duration() -> None:
    assert parse_size_input(2, "KB") == 2048
    assert parse_size_input(1.5, "MB") == int(1.5 * 1024 ** 2)
    assert format_duration(0.25) == "250 ms"
    assert format_duration(12.34) == "12.34 s"
    assert format_duration(125) == "2m 5s"
