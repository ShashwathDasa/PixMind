from pixmind.database import repository
from pixmind.database.schema import create_tables, get_schema_version
from pixmind.database.connection import get_connection


def test_create_tables():
    create_tables()

    with get_connection() as connection:
        cursor = connection.execute("""
                                    SELECT name
                                    FROM sqlite_master
                                    WHERE type = 'table'
                                    """)

        tables = {row["name"] for row in cursor.fetchall()}

    assert {"drives", "photos", "files", "schema_version"}.issubset(tables)


def test_schema_version():
    create_tables()

    assert get_schema_version() == 4


def test_foreign_keys_enabled():
    with get_connection() as connection:
        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

    assert result[0] == 1


def test_invalid_drive_status_rejected():
    create_tables()

    with get_connection() as connection:
        try:
            connection.execute("""
                               INSERT INTO drives (drive_id, status)
                               VALUES ('test_drive', 'connected')
                               """)
        except Exception:
            pass
        else:
            assert False, "Invalid drive status was accepted"
