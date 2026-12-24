import bcrypt
from flask_jwt_extended import create_access_token
from app.extensions import db
from app.models.user import User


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
    if User.query.filter_by(email=normalized_email).first():
        return None, "An account with this email already exists."

    user = User(
        name=name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role=role,
    )
    db.session.add(user)
    db.session.commit()
    return user, None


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
            db.session.commit()
        return
    admin = User(
        name=(name or "Admin").strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role="admin",
    )
    db.session.add(admin)
    db.session.commit()
