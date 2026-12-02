import uuid

import pytest

from pixmind.database.connection import get_connection
from pixmind.database.repository import create_photo, register_drive, register_file, update_file_status, \
    get_files_for_photo, get_photo, get_photo_id_by_checksum, update_photo_id_for_file


def test_register_drive():
    from pixmind.database.repository import register_drive

    drive_id = register_drive("volume-test-001", "Test HDD")

    assert drive_id is not None

    with get_connection() as connection:
        drive = connection.execute(
            "SELECT * FROM drives WHERE drive_id = ?",
            (drive_id,)
        ).fetchone()

    assert drive["label"] == "Test HDD"
    assert drive["status"] == "online"


def test_register_existing_drive():
    from pixmind.database.repository import register_drive

    first_id = register_drive("volume-test-002", "Test HDD")
    second_id = register_drive("volume-test-002", "Updated HDD")

    assert first_id == second_id

    with get_connection() as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM drives WHERE volume_guid = ?",
            ("volume-test-002",)
        ).fetchone()[0]

        drive = connection.execute(
            "SELECT * FROM drives WHERE volume_guid = ?",
            ("volume-test-002",)
        ).fetchone()

    assert count == 1
    assert drive["label"] == "Updated HDD"
    assert drive["status"] == "online"


def test_create_photo():
    metadata = {
        "date_taken": "2026:12:02 10:30:00",
        "camera_make": "Nikon",
        "camera_model": "Z7500",
        "width": 4000,
        "height": 3000,
        "format": "JPEG",
        "aspect_ratio": 4 / 3,
        "orientation": 1,
        "latitude": None,
        "longitude": None
    }

    photo_id = create_photo(metadata)

    with get_connection() as connection:
        photo = connection.execute("SELECT * FROM photos WHERE photo_id = ?", (photo_id,)).fetchone()

    assert photo is not None
    assert photo["camera_make"] == "Nikon"
    assert photo["width"] == 4000
    assert photo["height"] == 3000


def test_register_file():
    drive_id = register_drive("test-volume-guid", "Test Drive")

    photo_id = create_photo({
        "camera_make": "Nikon",
        "width": 4000,
        "height": 3000
    })
    file_path = f"photos/{uuid.uuid4().hex}.jpg"
    file_id = register_file(
        photo_id=photo_id,
        drive_id=drive_id,
        file_path=file_path,
        file_size=102400,
        checksum="abc123"
    )

    with get_connection() as connection:
        file_record = connection.execute(
            "SELECT * FROM files WHERE file_id = ?",
            (file_id,)
        ).fetchone()

    assert file_record is not None
    assert file_record["photo_id"] == photo_id
    assert file_record["drive_id"] == drive_id
    assert file_record["file_path"] == file_path
    assert file_record["checksum"] == "abc123"
    assert file_record["validation_status"] == "pending"


def test_multiple_files_can_reference_same_photo():
    drive1_id = register_drive("volume-guid-1", "Drive 1")
    drive2_id = register_drive("volume-guid-2", "Drive 2")

    photo_id = create_photo({
        "camera_make": "Nikon",
        "width": 4000,
        "height": 3000
    })

    file1_id = register_file(
        photo_id=photo_id,
        drive_id=drive1_id,
        file_path=f"photos/{uuid.uuid4().hex}.jpg",
    )

    file2_id = register_file(
        photo_id=photo_id,
        drive_id=drive2_id,
        file_path=f"photos/{uuid.uuid4().hex}.jpg")

    with get_connection() as connection:
        records = connection.execute(
            "SELECT * FROM files WHERE photo_id = ?",
            (photo_id,)
        ).fetchall()

    assert len(records) == 2
    assert {record["file_id"] for record in records} == {
        file1_id, file2_id
    }
    assert {record["drive_id"] for record in records} == {
        drive1_id, drive2_id
    }


def test_get_files_for_photo():
    drive_id = register_drive("retrieve-test-volume", "Retrieve Test")

    photo_id = create_photo({"camera_make": "Nikon"})

    register_file(photo_id, drive_id, "retrieve/photo1.jpg")
    register_file(photo_id, drive_id, "retrieve/photo2.jpg")

    files = get_files_for_photo(photo_id)

    assert len(files) == 2
    assert all(file["photo_id"] == photo_id for file in files)


def test_update_file_status():
    drive_id = register_drive("status-test-volume", "Status Test")
    photo_id = create_photo({})

    file_id = register_file(photo_id, drive_id, "status/photo.jpg")

    updated = update_file_status(file_id, "invalid", "Corrupted image")

    assert updated is True

    files = get_files_for_photo(photo_id)

    assert files[0]["validation_status"] == "invalid"
    assert files[0]["error"] == "Corrupted image"

    assert update_file_status("nonexistent-id", "valid") is False


def test_register_file_is_idempotent():
    drive_id = register_drive("idempotent-test-volume", "Test Drive")
    photo_id = create_photo({})

    first_id = register_file(photo_id, drive_id, "photos/test.jpg", file_size=100, checksum="hash1")

    second_id = register_file(photo_id, drive_id, "photos/test.jpg", file_size=200, checksum="hash2")

    files = get_files_for_photo(photo_id)

    assert first_id == second_id
    assert len(files) == 1
    assert files[0]["file_size"] == 200
    assert files[0]["checksum"] == "hash2"
    assert files[0]["validation_status"] == "pending"


def test_get_photo():
    photo_id = create_photo({})
    photo = get_photo(photo_id)
    assert photo is not None
    assert photo["photo_id"] == photo_id


def test_get_photo_returns_none_for_unknown_id():
    photo = get_photo("non-existent-id")

    assert photo is None


def test_get_photo_id_by_checksum():
    drive_id = register_drive("checksum-test-volume", "Test Drive")
    photo_id = create_photo({})
    checksum = f"test-{uuid.uuid4().hex}"

    register_file(
        photo_id=photo_id,
        drive_id=drive_id,
        file_path=f"photos/{uuid.uuid4().hex}.jpg",
        file_size=1024,
        checksum=checksum
    )

    result = get_photo_id_by_checksum(checksum)

    assert result == photo_id


def test_get_photo_id_by_checksum_returns_none_for_unknown_checksum():
    result = get_photo_id_by_checksum("unknown-checksum")

    assert result is None


def test_get_photo_id_by_checksum_raises_error_for_multiple_photos():
    drive_id = register_drive("duplicate-checksum-volume", "Test Drive")

    photo_id_1 = create_photo({})
    photo_id_2 = create_photo({})

    checksum = f"duplicate-{uuid.uuid4().hex}"

    register_file(photo_id=photo_id_1, drive_id=drive_id, file_path="photos/photo1.jpg", checksum=checksum)

    register_file(photo_id=photo_id_2, drive_id=drive_id, file_path="photos/photo2.jpg", checksum=checksum)

    with pytest.raises(
            ValueError,
            match="Same checksum is associated with multiple photos"
    ):
        get_photo_id_by_checksum(checksum)


def test_register_file_without_photo_id():
    drive_id = register_drive("unidentified-test-volume", "Test Drive")

    file_id = register_file(photo_id=None, drive_id=drive_id, file_path="photos/corrupted.jpg", file_size=1024,
                            checksum=None)

    assert file_id is not None

    with get_connection() as connection:
        result = connection.execute(
            "SELECT * FROM files WHERE file_id = ?",
            (file_id,)
        ).fetchone()

    assert result is not None
    assert result["photo_id"] is None


def test_update_photo_id_for_file():
    drive_id = register_drive("update-photo-test-volume", "Test Drive")

    file_id = register_file(
        photo_id=None,
        drive_id=drive_id,
        file_path="photos/update-test.jpg",
        file_size=1024,
        checksum="update-photo-test-checksum"
    )

    photo_id = create_photo({
        "width": 1920,
        "height": 1080,
        "format": "JPEG"
    })

    result = update_photo_id_for_file(file_id, photo_id)

    assert result is True

    files = get_files_for_photo(photo_id)

    assert len(files) >= 1
    assert any(file["file_id"] == file_id for file in files)


def test_update_photo_id_for_unknown_file():
    result = update_photo_id_for_file("non-existent-file-id", "non-existent-photo-id")

    assert result is False
