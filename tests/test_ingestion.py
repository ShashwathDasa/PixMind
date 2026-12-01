from PIL import Image

from pixmind.ingestion import ingest_directory


def test_ingest_directory_returns_metadata_for_images(tmp_path):
    # Arrange: Create sample files
    jpg_file = tmp_path / "photo.jpg"
    png_file = tmp_path / "family.png"
    pdf_file = tmp_path / "document.pdf"

    jpg_file.write_text("Sample photo content")
    png_file.write_text("Sample family photo")
    pdf_file.write_text("Sample document")

    # Act: Execute ingestion
    results = ingest_directory(tmp_path)

    # Assert: Verify results
    assert len(results) == 2

    filenames = [item["filename"] for item in results]

    assert "photo.jpg" in filenames
    assert "family.png" in filenames
    assert "document.pdf" not in filenames

    # Verify metadata fields
    for item in results:
        assert "filename" in item
        assert "full_path" in item
        assert "extension" in item
        assert "file_size" in item
        assert "modified_time" in item


def test_ingest_valid_images(tmp_path):
    Image.new("RGB", (800, 600), "blue").save(tmp_path / "holiday.jpg")
    Image.new("RGB", (400, 400), "red").save(tmp_path / "family.png")

    results = ingest_directory(tmp_path)

    assert len(results) == 2

    holiday = next(item for item in results if item["filename"] == "holiday.jpg")

    assert holiday["is_valid_image"] is True
    assert holiday["width"] == 800
    assert holiday["height"] == 600
    assert holiday["format"] == "JPEG"
    assert holiday["camera_make"] is None
    assert holiday["latitude"] is None


def test_ingest_invalid_image(tmp_path):
    invalid_file = tmp_path / "broken.jpg"
    invalid_file.write_text("This is not an image")

    results = ingest_directory(tmp_path)

    assert len(results) == 1
    assert results[0]["is_valid_image"] is False
    assert results[0]["error"] is not None


def test_ingest_ignores_unsupported_files(tmp_path):
    Image.new("RGB", (800, 600)).save(tmp_path / "photo.jpg")

    (tmp_path / "document.pdf").write_text("Not an image")

    results = ingest_directory(tmp_path)

    assert len(results) == 1
    assert results[0]["filename"] == "photo.jpg"


def test_ingest_empty_directory(tmp_path):
    results = ingest_directory(tmp_path)

    assert results == []
