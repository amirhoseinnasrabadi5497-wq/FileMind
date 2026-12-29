"""Unit tests for rule-based file classification."""

from filemind.core.classifier import classify_filename, normalize_extension


def test_all_eight_categories() -> None:
    assert classify_filename("vacation.JPG") == "Images"
    assert classify_filename("invoice.pdf") == "Documents"
    assert classify_filename("trailer.mkv") == "Videos"
    assert classify_filename("podcast.flac") == "Audio"
    assert classify_filename("bundle.tar.gz") == "Archives"
    assert classify_filename("main.py") == "Code"
    assert classify_filename("installer.msi") == "Installers"
    assert classify_filename("blob.unknownext") == "Others"


def test_special_filenames_and_extensions() -> None:
    assert classify_filename("Dockerfile") == "Code"
    assert classify_filename("Makefile") == "Code"
    assert classify_filename(".gitignore") == "Code"
    assert classify_filename("README") == "Documents"
    assert normalize_extension("archive.tar.gz") == ".tar.gz"
    assert normalize_extension("PHOTO.PNG") == ".png"
    assert normalize_extension("noext") == ""
