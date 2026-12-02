import uuid

from pixmind.database.connection import get_connection


def register_drive(volume_guid, label):
    with get_connection() as connection:
        existing_drive = connection.execute(
            """
            SELECT drive_id
            FROM drives
            WHERE volume_guid = ?
            """,
            (volume_guid,)
        ).fetchone()

        if existing_drive:
            drive_id = existing_drive["drive_id"]

            connection.execute(
                """
                UPDATE drives
                SET label        = ?,
                    status       = 'online',
                    last_seen_at = CURRENT_TIMESTAMP
                WHERE drive_id = ?
                """,
                (label, drive_id)
            )

            return drive_id

        drive_id = str(uuid.uuid4())

        connection.execute(
            """
            INSERT INTO drives (drive_id,
                                volume_guid,
                                label,
                                status,
                                last_seen_at)
            VALUES (?, ?, ?, 'online', CURRENT_TIMESTAMP)
            """,
            (drive_id, volume_guid, label)
        )

        return drive_id


def create_photo(metadata):
    photo_id = str(uuid.uuid4())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO photos (photo_id,
                                date_taken,
                                camera_make,
                                camera_model,
                                width,
                                height,
                                format,
                                aspect_ratio,
                                orientation,
                                latitude,
                                longitude)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                photo_id,
                metadata.get("date_taken"),
                metadata.get("camera_make"),
                metadata.get("camera_model"),
                metadata.get("width"),
                metadata.get("height"),
                metadata.get("format"),
                metadata.get("aspect_ratio"),
                metadata.get("orientation"),
                metadata.get("latitude"),
                metadata.get("longitude"),
            )
        )

    return photo_id


def register_file(
        photo_id,
        drive_id,
        file_path,
        file_size=None,
        checksum=None
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO files (file_id,
                               photo_id,
                               drive_id,
                               file_path,
                               file_size,
                               checksum,
                               validation_status,
                               error)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL) ON CONFLICT(drive_id, file_path)
            DO
            UPDATE SET
                photo_id = excluded.photo_id,
                file_size = excluded.file_size,
                checksum = excluded.checksum,
                validation_status = 'pending',
                error = NULL
            """,
            (
                str(uuid.uuid4()),
                photo_id,
                drive_id,
                file_path,
                file_size,
                checksum
            )
        )

        result = connection.execute(
            """
            SELECT file_id
            FROM files
            WHERE drive_id = ?
              AND file_path = ?
            """,
            (drive_id, file_path)
        ).fetchone()

        return result["file_id"]


def get_files_for_photo(photo_id):
    with get_connection() as connection:
        files = connection.execute(
            """
            SELECT *
            FROM files
            WHERE photo_id = ?
            """,
            (photo_id,)
        ).fetchall()

        return [dict(file) for file in files]


def update_file_status(file_id, status, error=None):
    with get_connection() as connection:
        result = connection.execute(
            """
            UPDATE files
            SET validation_status = ?,
                error             = ?
            WHERE file_id = ?
            """,
            (status, error, file_id)
        )

        return result.rowcount > 0


def get_photo(photo_id):
    with get_connection() as connection:
        photo = connection.execute(
            """
            SELECT *
            FROM photos
            WHERE photo_id = ?
            """,
            (photo_id,)
        ).fetchone()

        return dict(photo) if photo else None


def get_photo_id_by_checksum(checksum):
    with get_connection() as connection:
        results = connection.execute(
            """
            SELECT DISTINCT photo_id
            FROM files
            WHERE checksum = ?
              AND photo_id IS NOT NULL
            """,
            (checksum,)
        ).fetchall()

        if len(results) > 1:
            raise ValueError(
                "Same checksum is associated with multiple photos"
            )

        return results[0]["photo_id"] if results else None


def update_photo_id_for_file(file_id, photo_id):
    with get_connection() as connection:
        result = connection.execute(
            """
            UPDATE files
            SET photo_id = ?
            WHERE file_id = ?
            """,
            (photo_id, file_id)
        )

        return result.rowcount > 0
