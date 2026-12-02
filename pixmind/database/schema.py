from pixmind.database.connection import get_connection

CURRENT_SCHEMA_VERSION = 4


def create_tables():
    with get_connection() as connection:

        # Create schema version table
        connection.execute("""
                           CREATE TABLE IF NOT EXISTS schema_version
                           (
                               version
                               INTEGER
                               NOT
                               NULL
                           )
                           """)

        # Create drives table
        connection.execute("""
                           CREATE TABLE IF NOT EXISTS drives
                           (
                               drive_id
                               TEXT
                               PRIMARY
                               KEY,
                               volume_guid
                               TEXT
                               UNIQUE,
                               label
                               TEXT,
                               status
                               TEXT
                               NOT
                               NULL
                               DEFAULT
                               'offline'
                               CHECK (
                               status
                               IN
                           (
                               'online',
                               'offline'
                           )),
                               last_seen_at TEXT,
                               last_scanned_at TEXT,
                               created_at TEXT DEFAULT CURRENT_TIMESTAMP
                               )
                           """)

        # Create photos table
        connection.execute("""
                           CREATE TABLE IF NOT EXISTS photos
                           (
                               photo_id
                               TEXT
                               PRIMARY
                               KEY,
                               date_taken
                               TEXT,
                               camera_make
                               TEXT,
                               camera_model
                               TEXT,
                               width
                               INTEGER,
                               height
                               INTEGER,
                               format
                               TEXT,
                               aspect_ratio
                               REAL,
                               orientation
                               INTEGER,
                               latitude
                               REAL,
                               longitude
                               REAL,
                               created_at
                               TEXT
                               DEFAULT
                               CURRENT_TIMESTAMP
                           )
                           """)

        # Create files table
        # photo_id is nullable because a physical file can exist
        # before PixMind identifies its corresponding logical photo.
        connection.execute("""
                           CREATE TABLE IF NOT EXISTS files
                           (
                               file_id
                               TEXT
                               PRIMARY
                               KEY,
                               photo_id
                               TEXT,
                               drive_id
                               TEXT
                               NOT
                               NULL,
                               file_path
                               TEXT
                               NOT
                               NULL,
                               file_size
                               INTEGER,
                               checksum
                               TEXT,
                               validation_status
                               TEXT
                               NOT
                               NULL
                               DEFAULT
                               'pending'
                               CHECK (
                               validation_status
                               IN
                           (
                               'pending',
                               'valid',
                               'invalid',
                               'unreadable'
                           )),
                               error TEXT,
                               modified_time REAL,
                               created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                               FOREIGN KEY
                           (
                               photo_id
                           )
                               REFERENCES photos
                           (
                               photo_id
                           ),
                               FOREIGN KEY
                           (
                               drive_id
                           )
                               REFERENCES drives
                           (
                               drive_id
                           ),
                               UNIQUE
                           (
                               drive_id,
                               file_path
                           )
                               )
                           """)

        # Read existing schema version
        version = connection.execute(
            "SELECT version FROM schema_version LIMIT 1"
        ).fetchone()

        if version is None:
            connection.execute(
                "INSERT INTO schema_version (version) VALUES (1)"
            )
            current_version = 1
        else:
            current_version = version["version"]

        # Migration: Version 1 -> Version 2
        if current_version < 2:

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(drives)"
                ).fetchall()
            }

            if "status" not in columns:
                connection.execute("""
                                   ALTER TABLE drives
                                       ADD COLUMN status TEXT NOT NULL DEFAULT 'offline'
                                           CHECK (status IN ('online', 'offline'))
                                   """)

            if "last_seen_at" not in columns:
                connection.execute("""
                                   ALTER TABLE drives
                                       ADD COLUMN last_seen_at TEXT
                                   """)

            if "last_scanned_at" not in columns:
                connection.execute("""
                                   ALTER TABLE drives
                                       ADD COLUMN last_scanned_at TEXT
                                   """)

            connection.execute(
                "UPDATE schema_version SET version = 2"
            )

            current_version = 2

        # Migration: Version 2 -> Version 3
        if current_version < 3:

            columns = {
                row["name"]: row
                for row in connection.execute(
                    "PRAGMA table_info(files)"
                ).fetchall()
            }

            checksum_column = columns.get("checksum")

            needs_rebuild = (
                    checksum_column is None
                    or checksum_column["notnull"] == 1
                    or "validation_status" not in columns
                    or "error" not in columns
            )

            if needs_rebuild:
                connection.execute("""
                                   CREATE TABLE files_new
                                   (
                                       file_id           TEXT PRIMARY KEY,
                                       photo_id          TEXT NOT NULL,
                                       drive_id          TEXT NOT NULL,
                                       file_path         TEXT NOT NULL,
                                       file_size         INTEGER,
                                       checksum          TEXT,
                                       validation_status TEXT NOT NULL DEFAULT 'pending'
                                           CHECK (validation_status IN (
                                                                        'pending',
                                                                        'valid',
                                                                        'invalid',
                                                                        'unreadable'
                                               )),
                                       error             TEXT,
                                       modified_time     REAL,
                                       created_at        TEXT          DEFAULT CURRENT_TIMESTAMP,

                                       FOREIGN KEY (photo_id)
                                           REFERENCES photos (photo_id),

                                       FOREIGN KEY (drive_id)
                                           REFERENCES drives (drive_id),

                                       UNIQUE (drive_id, file_path)
                                   )
                                   """)

                connection.execute("""
                                   INSERT INTO files_new (file_id,
                                                          photo_id,
                                                          drive_id,
                                                          file_path,
                                                          file_size,
                                                          checksum,
                                                          modified_time,
                                                          created_at)
                                   SELECT file_id,
                                          photo_id,
                                          drive_id,
                                          file_path,
                                          file_size,
                                          checksum,
                                          modified_time,
                                          created_at
                                   FROM files
                                   """)

                connection.execute("DROP TABLE files")

                connection.execute("""
                                   ALTER TABLE files_new RENAME TO files
                                   """)

            connection.execute(
                "UPDATE schema_version SET version = 3"
            )

            current_version = 3

        # Migration: Version 3 -> Version 4
        # Make photo_id nullable in the files table.
        if current_version < 4:

            columns = {
                row["name"]: row
                for row in connection.execute(
                    "PRAGMA table_info(files)"
                ).fetchall()
            }

            photo_id_column = columns["photo_id"]

            if photo_id_column["notnull"] == 1:
                connection.execute("""
                                   CREATE TABLE files_new
                                   (
                                       file_id           TEXT PRIMARY KEY,
                                       photo_id          TEXT,
                                       drive_id          TEXT NOT NULL,
                                       file_path         TEXT NOT NULL,
                                       file_size         INTEGER,
                                       checksum          TEXT,
                                       validation_status TEXT NOT NULL DEFAULT 'pending'
                                           CHECK (validation_status IN (
                                                                        'pending',
                                                                        'valid',
                                                                        'invalid',
                                                                        'unreadable'
                                               )),
                                       error             TEXT,
                                       modified_time     REAL,
                                       created_at        TEXT          DEFAULT CURRENT_TIMESTAMP,

                                       FOREIGN KEY (photo_id)
                                           REFERENCES photos (photo_id),

                                       FOREIGN KEY (drive_id)
                                           REFERENCES drives (drive_id),

                                       UNIQUE (drive_id, file_path)
                                   )
                                   """)

                connection.execute("""
                                   INSERT INTO files_new (file_id,
                                                          photo_id,
                                                          drive_id,
                                                          file_path,
                                                          file_size,
                                                          checksum,
                                                          validation_status,
                                                          error,
                                                          modified_time,
                                                          created_at)
                                   SELECT file_id,
                                          photo_id,
                                          drive_id,
                                          file_path,
                                          file_size,
                                          checksum,
                                          validation_status,
                                          error,
                                          modified_time,
                                          created_at
                                   FROM files
                                   """)

                connection.execute("DROP TABLE files")

                connection.execute("""
                                   ALTER TABLE files_new RENAME TO files
                                   """)

            connection.execute(
                "UPDATE schema_version SET version = 4"
            )

            current_version = 4


def get_schema_version():
    with get_connection() as connection:
        result = connection.execute(
            "SELECT version FROM schema_version LIMIT 1"
        ).fetchone()

        return result["version"] if result else 0
