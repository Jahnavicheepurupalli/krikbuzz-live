import re

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_BUCKETS = ("0-5", "6-10", "11+")
MATCH_ID_REGEX = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def validate_email(email):
    return bool(email and isinstance(email, str) and EMAIL_REGEX.match(email.strip()))


def validate_password(password):
    return bool(password and isinstance(password, str) and len(password) >= 6)


def validate_name(name):
    return bool(name and isinstance(name, str) and 2 <= len(name.strip()) <= 100)


def validate_match_id(match_id):
    return bool(match_id and isinstance(match_id, str) and MATCH_ID_REGEX.match(match_id))


def validate_bucket(bucket):
    return bucket in VALID_BUCKETS


def validate_chat_text(text):
    if not text or not isinstance(text, str):
        return False, "Message text is required."
    cleaned = text.strip()
    if not cleaned:
        return False, "Message cannot be empty."
    if len(cleaned) > 500:
        return False, "Message must be 500 characters or fewer."
    return True, cleaned
