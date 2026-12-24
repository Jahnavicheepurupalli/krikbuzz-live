import logging
import time
import bcrypt
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError, OperationalError
from app.extensions import db
from app.models.user import User
from app.utils.db_utils import commit_with_retry, is_sqlite_locked_error

logger = logging.getLogger(__name__)


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except Exception:
        return False


def create_user_token(user: User) -> str:
    return create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "name": user.name, "email": user.email},
    )


def register_user(name: str, email: str, password: str, role: str = "fan"):
    normalized_email = email.strip().lower()
    cleaned_name = name.strip()

    # Compute bcrypt hash BEFORE opening any SQLite read/write transaction
    password_hash = hash_password(password)

    max_retries = 4
    base_delay = 0.1
    for attempt in range(max_retries + 1):
        try:
            if User.query.filter_by(email=normalized_email).first():
                db.session.rollback()
                return None, "An account with this email already exists."

            user = User(
                name=cleaned_name,
                email=normalized_email,
                password_hash=password_hash,
                role=role,
            )
            db.session.add(user)
            db.session.commit()
            return user, None
        except IntegrityError:
            db.session.rollback()
            return None, "An account with this email already exists."
        except OperationalError as exc:
            db.session.rollback()
            if not is_sqlite_locked_error(exc) or attempt >= max_retries:
                logger.warning("Signup failed due to SQLite OperationalError: %s", exc.orig)
                return None, "Database is temporarily busy. Please try again."
            delay = base_delay * (2 ** attempt)
            logger.warning(
                "Transient SQLite lock during signup (attempt %d/%d); retrying in %.2fs",
                attempt + 1,
                max_retries,
                delay,
            )
            time.sleep(delay)

    return None, "Database is temporarily busy. Please try again."


def authenticate_user(email: str, password: str):
    normalized_email = email.strip().lower()
    user = User.query.filter_by(email=normalized_email).first()
    if not user or not verify_password(password, user.password_hash):
        return None, "Invalid email or password."
    return user, None


def bootstrap_admin(name: str, email: str, password: str):
    if not email or not password:
        return
    normalized_email = email.strip().lower()
    existing = User.query.filter_by(email=normalized_email).first()
    if existing:
        if existing.role != "admin":
            existing.role = "admin"
            commit_with_retry(db.session)
        return
    admin = User(
        name=(name or "Admin").strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role="admin",
    )
    db.session.add(admin)
    try:
        commit_with_retry(db.session)
    except IntegrityError:
        db.session.rollback()
