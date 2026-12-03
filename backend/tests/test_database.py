import pytest
from sqlalchemy.exc import IntegrityError, ResourceClosedError

from backend.app.database import initialize_database


def test_initialization_creates_parent_directories_and_preserves_data(tmp_path):
    database_path = tmp_path / "nested" / "marketpulse.sqlite3"
    database = initialize_database(database_path)

    with database.begin() as connection:
        assert connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        connection.exec_driver_sql("CREATE TABLE sample (value TEXT NOT NULL)")
        connection.exec_driver_sql("INSERT INTO sample VALUES (?)", ("persisted",))

    reopened = initialize_database(database_path)

    with reopened.connect() as connection:
        assert connection.exec_driver_sql("SELECT value FROM sample").scalar_one() == "persisted"


def test_connection_rolls_back_failed_writes_and_closes(tmp_path):
    database_path = tmp_path / "marketpulse.sqlite3"
    database = initialize_database(database_path)

    with database.begin() as connection:
        connection.exec_driver_sql("CREATE TABLE sample (value TEXT NOT NULL)")

    with pytest.raises(IntegrityError):
        with database.begin() as connection:
            connection.exec_driver_sql("INSERT INTO sample VALUES (?)", ("rolled back",))
            connection.exec_driver_sql("INSERT INTO sample VALUES (NULL)")

    with pytest.raises(ResourceClosedError):
        connection.exec_driver_sql("SELECT 1")

    with database.connect() as connection:
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM sample").scalar_one() == 0
