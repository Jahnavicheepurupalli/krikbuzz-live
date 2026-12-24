import logging
import time
from sqlalchemy.exc import OperationalError

logger = logging.getLogger(__name__)

_LOCK_ERROR_MARKERS = (
    "database is locked",
    "database table is locked",
    "sqlite_busy",
)


def is_sqlite_locked_error(exc: Exception) -> bool:
    """Return True only for transient SQLite busy/locked OperationalErrors."""
    if not isinstance(exc, OperationalError):
        return False
    msg = str(getattr(exc, "orig", exc)).lower()
    return any(marker in msg for marker in _LOCK_ERROR_MARKERS)


def commit_with_retry(session, max_retries: int = 4, base_delay: float = 0.1) -> None:
    """
    Commit the SQLAlchemy session with bounded exponential-backoff retries
    for transient SQLite busy/locked errors only.

    Always rolls back before retrying. Re-raises immediately for any
    unrelated database error (e.g., IntegrityError, syntax errors, schema errors).
    """
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            session.commit()
            return
        except OperationalError as exc:
            session.rollback()
            if not is_sqlite_locked_error(exc) or attempt >= max_retries:
                raise
            last_exc = exc
            delay = base_delay * (2 ** attempt)
            logger.warning(
                "Transient SQLite lock on commit (attempt %d/%d); retrying in %.2fs",
                attempt + 1,
                max_retries,
                delay,
            )
            time.sleep(delay)
    if last_exc is not None:
        raise last_exc
