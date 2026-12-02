import shutil

import pytest
from PIL import Image

import pixmind.database.connection as db_connection

from pixmind.database.schema import create_tables
from pixmind.database.repository import register_drive
from pixmind.database.connection import get_connection
from pixmind.ingestion import ingest_directory


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """
    Give every test its own temporary SQLite database.
    This prevents tests from affecting the real PixMind database.
    """
    database_path = tmp_path / "test_pixmind.db"

    monkeypatch.setattr(
        db_connection,
        "DATABASE_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        db_connection,
        "DATABASE_PATH",
        database_path
    )

    create_tables()

    return database_path


def create_test_image(file_path):
    """Create a small valid JPEG image."""
    image = Image.new("RGB", (100, 100), color="red")
    image.save(file_path, format="JPEG")


def test_ingest_valid_image(test_database, tmp_path):
    photo_directory = tmp_path / "photos"
    photo_directory.mkdir()

    image_path = photo_directory / "holiday.jpg"
    create_test_image(image_path)

    drive_id = register_drive("volume-valid-001", "Test Drive")

    results = ingest_directory(
        photo_directory,
        drive_id
    )

    assert len(results) == 1
    assert results[0]["validation_status"] == "valid"
    assert results[0]["photo_id"] is not None

    with get_connection() as connection:
        photos = connection.execute(
            "SELECT * FROM photos"
        ).fetchall()

        files = connection.execute(
            "SELECT * FROM files"
        ).fetchall()

    assert len(photos) == 1
    assert len(files) == 1
    assert files[0]["photo_id"] == photos[0]["photo_id"]


def test_duplicate_images_across_two_drives(test_database, tmp_path):
    drive_a_directory = tmp_path / "drive_a"
    drive_b_directory = tmp_path / "drive_b"

    drive_a_directory.mkdir()
    drive_b_directory.mkdir()

    image_a = drive_a_directory / "holiday.jpg"
    image_b = drive_b_directory / "backup.jpg"

    create_test_image(image_a)

    # Make an exact copy of the original file.
    shutil.copyfile(image_a, image_b)

    drive_a_id = register_drive("volume-duplicate-a", "Drive A")
    drive_b_id = register_drive("volume-duplicate-b", "Drive B")

    results_a = ingest_directory(drive_a_directory, drive_a_id)
    results_b = ingest_directory(drive_b_directory, drive_b_id)

    photo_id_a = results_a[0]["photo_id"]
    photo_id_b = results_b[0]["photo_id"]

    assert photo_id_a == photo_id_b

    with get_connection() as connection:
        photos = connection.execute(
            "SELECT * FROM photos"
        ).fetchall()

        files = connection.execute(
            "SELECT * FROM files"
        ).fetchall()

    assert len(photos) == 1
    assert len(files) == 2


def test_ingest_corrupted_image(test_database, tmp_path):
    photo_directory = tmp_path / "corrupted_photos"
    photo_directory.mkdir()

    corrupted_image = photo_directory / "corrupted.jpg"
    corrupted_image.write_text(
        "This is not a valid image",
        encoding="utf-8"
    )

    drive_id = register_drive(
        "volume-corrupted-001",
        "Corrupted Drive"
    )

    results = ingest_directory(
        photo_directory,
        drive_id
    )

    assert len(results) == 1
    assert results[0]["validation_status"] == "invalid"
    assert results[0]["photo_id"] is None
    assert results[0]["checksum"] is not None

    with get_connection() as connection:
        files = connection.execute(
            "SELECT * FROM files"
        ).fetchall()

        photos = connection.execute(
            "SELECT * FROM photos"
        ).fetchall()

    assert len(files) == 1
    assert files[0]["photo_id"] is None
    assert files[0]["validation_status"] == "invalid"
    assert len(photos) == 0


def test_repeated_scan_does_not_create_duplicate_records(
        test_database,
        tmp_path
):
    photo_directory = tmp_path / "repeat_photos"
    photo_directory.mkdir()

    image_path = photo_directory / "holiday.jpg"
    create_test_image(image_path)

    drive_id = register_drive(
        "volume-repeat-001",
        "Repeat Drive"
    )

    first_scan = ingest_directory(photo_directory, drive_id)
    second_scan = ingest_directory(photo_directory, drive_id)

    # The same physical file should retain its file ID.
    assert first_scan[0]["file_id"] == second_scan[0]["file_id"]

    with get_connection() as connection:
        photos = connection.execute(
            "SELECT * FROM photos"
        ).fetchall()

        files = connection.execute(
            "SELECT * FROM files"
        ).fetchall()

    assert len(photos) == 1
    assert len(files) == 1
