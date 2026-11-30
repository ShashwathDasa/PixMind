import pytest

from pixmind.metadata import extract_metadata


def test_extract_metadata_returns_file_information(tmp_path):
    photo = tmp_path / "holiday.jpg"
    photo.write_text("PixMind test image")

    result = extract_metadata(photo)

    assert result["filename"] == "holiday.jpg"
    assert result["full_path"] == str(photo.resolve())
    assert result["extension"] == ".jpg"
    assert result["file_size"] == photo.stat().st_size
    assert result["modified_time"] == photo.stat().st_mtime


def test_extract_metadata_normalizes_extension(tmp_path):
    photo = tmp_path / "HOLIDAY.JPG"
    photo.touch()

    result = extract_metadata(photo)

    assert result["extension"] == ".jpg"


def test_extract_metadata_raises_error_for_missing_file(tmp_path):
    photo = tmp_path / "missing.jpg"

    with pytest.raises(FileNotFoundError):
        extract_metadata(photo)
