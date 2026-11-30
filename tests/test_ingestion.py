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
