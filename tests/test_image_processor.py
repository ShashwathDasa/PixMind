import pytest
from PIL import Image

from pixmind.image_processor import validate_image, extract_image_properties, extract_exif_metadata


def test_validate_valid_jpeg(tmp_path):
    photo = tmp_path / "holiday.jpg"
    Image.new("RGB", (800, 600), color="blue").save(photo)

    assert validate_image(photo) is True


def test_validate_valid_png(tmp_path):
    photo = tmp_path / "family.png"
    Image.new("RGB", (800, 600), color="red").save(photo)

    assert validate_image(photo) is True


def test_validate_uppercase_extension(tmp_path):
    photo = tmp_path / "HOLIDAY.JPG"
    Image.new("RGB", (800, 600), color="blue").save(photo)

    assert validate_image(photo) is True


def test_reject_invalid_image_contents(tmp_path):
    photo = tmp_path / "holiday.jpg"
    photo.write_text("PixMind test image")

    assert validate_image(photo) is False


def test_reject_empty_image_file(tmp_path):
    photo = tmp_path / "empty.jpg"
    photo.touch()

    assert validate_image(photo) is False


def test_raise_error_for_missing_file(tmp_path):
    photo = tmp_path / "missing.jpg"

    with pytest.raises(FileNotFoundError):
        validate_image(photo)


def test_reject_corrupt_image(tmp_path):
    photo = tmp_path / "corrupt.jpg"

    # Create a valid JPEG first
    Image.new("RGB", (800, 600)).save(photo)

    # Corrupt its contents
    photo.write_bytes(b"not a valid image")

    assert validate_image(photo) is False


def test_extract_landscape_image_properties(tmp_path):
    photo = tmp_path / "landscape.jpg"
    Image.new("RGB", (800, 600)).save(photo)

    result = extract_image_properties(photo)

    assert result["width"] == 800
    assert result["height"] == 600
    assert result["format"] == "JPEG"
    assert result["mode"] == "RGB"
    assert result["aspect_ratio"] == 800 / 600


def test_extract_exif_from_image_without_metadata(tmp_path):
    photo = tmp_path / "no_exif.jpg"
    Image.new("RGB", (800, 600)).save(photo)

    result = extract_exif_metadata(photo)

    assert result == {
        "date_taken": None,
        "camera_make": None,
        "camera_model": None,
        "orientation": None,
        "latitude": None,
        "longitude": None
    }
