import pytest

from pixmind.scanner import find_images
def test_find_images_returns_supported_files(tmp_path):
    jpg_file = tmp_path / "photo.jpg"
    png_file = tmp_path / "family.png"
    pdf_file = tmp_path / "document.pdf"

    nested_folder = tmp_path / "vacation"
    nested_folder.mkdir()
    nested_image = nested_folder / "beach.jpg"
    nested_image.touch()

    jpg_file.touch()
    png_file.touch()
    pdf_file.touch()

    result = find_images(tmp_path)

    assert len(result) == 3
    assert jpg_file in result
    assert png_file in result
    assert nested_image in result
    assert pdf_file not in result


def test_find_images_supports_uppercase_extensions(tmp_path):
    photo_file = tmp_path / "PHOTO.JPG"
    family_file = tmp_path / "FAMILY.PNG"

    photo_file.touch()
    family_file.touch()

    result = find_images(tmp_path)

    assert len(result) == 2
    assert photo_file in result
    assert family_file in result

def test_find_images_raises_error_for_missing_directory(tmp_path):
    missing_folder = tmp_path / "does_not_exist"

    with pytest.raises(FileNotFoundError):
        find_images(missing_folder)

def test_find_images_raises_error_for_file_path(tmp_path):
    file_path = tmp_path / "photo.jpg"
    file_path.touch()

    with pytest.raises(NotADirectoryError):
        find_images(file_path)