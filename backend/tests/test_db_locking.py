import concurrent.futures
import sqlite3
from unittest.mock import MagicMock

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app import create_app
from app.config import Config
from app.extensions import db
from app.utils.db_utils import commit_with_retry, is_sqlite_locked_error


def _make_op_error(message: str) -> OperationalError:
    return OperationalError("COMMIT", {}, sqlite3.OperationalError(message))


def test_is_sqlite_locked_error_classification():
    assert is_sqlite_locked_error(_make_op_error("database is locked")) is True
    assert is_sqlite_locked_error(_make_op_error("database table is locked")) is True
    assert is_sqlite_locked_error(_make_op_error("SQLITE_BUSY")) is True
    assert is_sqlite_locked_error(_make_op_error("no such table: users")) is False
    assert is_sqlite_locked_error(
        IntegrityError("INSERT", {}, sqlite3.IntegrityError("UNIQUE constraint failed"))
    ) is False


def test_commit_with_retry_succeeds_after_transient_lock():
    session = MagicMock()
    session.commit.side_effect = [
        _make_op_error("database is locked"),
        _make_op_error("database is locked"),
        None,
    ]
    commit_with_retry(session, max_retries=3, base_delay=0.001)
    assert session.commit.call_count == 3
    assert session.rollback.call_count == 2


def test_commit_with_retry_does_not_retry_unrelated_errors():
    session = MagicMock()
    session.commit.side_effect = _make_op_error("no such column: foo")
    with pytest.raises(OperationalError):
        commit_with_retry(session, max_retries=3, base_delay=0.001)
    assert session.commit.call_count == 1
    assert session.rollback.call_count == 1


def test_commit_with_retry_does_not_retry_integrity_error():
    session = MagicMock()
    session.commit.side_effect = IntegrityError(
        "INSERT", {}, sqlite3.IntegrityError("UNIQUE constraint failed")
    )
    with pytest.raises(IntegrityError):
        commit_with_retry(session, max_retries=3, base_delay=0.001)
    assert session.commit.call_count == 1


def test_commit_with_retry_raises_after_max_retries():
    session = MagicMock()
    session.commit.side_effect = _make_op_error("database is locked")
    with pytest.raises(OperationalError):
        commit_with_retry(session, max_retries=2, base_delay=0.001)
    assert session.commit.call_count == 3
    assert session.rollback.call_count == 3


def test_file_sqlite_pragmas_and_concurrent_signups(tmp_path):
    db_file = tmp_path / "test_concurrent.db"

    class FileTestConfig(Config):
        TESTING = True
        SIMULATOR_ENABLED = False
        GROQ_API_KEY = ""
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file.as_posix()}"

    app = create_app(FileTestConfig)
    with app.app_context():
        busy = db.session.execute(text("PRAGMA busy_timeout")).scalar()
        fk = db.session.execute(text("PRAGMA foreign_keys")).scalar()
        mode = db.session.execute(text("PRAGMA journal_mode")).scalar()
        assert int(busy) >= 30000
        assert int(fk) == 1
        assert str(mode).lower() == "wal"

    def signup_user(idx: int):
        with app.test_client() as client:
            return client.post(
                "/api/auth/signup",
                json={
                    "name": f"Fan {idx}",
                    "email": f"fan{idx}@example.com",
                    "password": "password123",
                },
            ).status_code

    # 8 concurrent distinct signups (matching Gunicorn --threads 8)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(signup_user, range(8)))
    assert all(code == 201 for code in results), f"Expected all 201, got {results}"

    # 4 concurrent duplicate signups for the same email: exactly 1 succeeds (201), 3 conflict (409)
    def signup_same(_):
        with app.test_client() as client:
            return client.post(
                "/api/auth/signup",
                json={
                    "name": "Dup Fan",
                    "email": "dup@example.com",
                    "password": "password123",
                },
            ).status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        dup_results = list(pool.map(signup_same, range(4)))
    assert dup_results.count(201) == 1, f"Expected exactly 1x 201, got {dup_results}"
    assert dup_results.count(409) == 3, f"Expected 3x 409, got {dup_results}"
