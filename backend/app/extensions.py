import logging
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sock import Sock
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

db = SQLAlchemy()
jwt = JWTManager()
sock = Sock()
cors = CORS()


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable busy_timeout, foreign keys, WAL mode, and NORMAL sync on SQLite connections."""
    module_name = type(dbapi_connection).__module__
    if "sqlite" not in module_name:
        return

    cursor = dbapi_connection.cursor()
    try:
        # Always set busy_timeout FIRST so subsequent pragmas wait instead of failing fast
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception as exc:
        logger.warning("Failed to set SQLite busy_timeout/foreign_keys: %s", exc)

    try:
        # WAL mode persists on the database file; skipped gracefully for :memory:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
    except Exception as exc:
        logger.debug("SQLite WAL mode pragma skipped or busy: %s", exc)
    finally:
        cursor.close()
