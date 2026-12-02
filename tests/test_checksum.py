import pytest

from pixmind.checksum import calculate_checksum


def test_identical_files_have_same_checksum(tmp_path):
    file1 = tmp_path / "photo1.jpg"
    file2 = tmp_path / "photo2.jpg"

    file1.write_bytes(b"same image content")
    file2.write_bytes(b"same image content")

    assert calculate_checksum(file1) == calculate_checksum(file2)


def test_different_files_have_different_checksums(tmp_path):
    file1 = tmp_path / "photo1.jpg"
    file2 = tmp_path / "photo2.jpg"

    file1.write_bytes(b"image one")
    file2.write_bytes(b"image two")

    assert calculate_checksum(file1) != calculate_checksum(file2)


def test_missing_file_raises_error(tmp_path):
    missing_file = tmp_path / "missing.jpg"

    with pytest.raises(FileNotFoundError):
        calculate_checksum(missing_file)
