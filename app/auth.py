import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from .database import connect
from .errors import ApiError, forbidden
from .validation import LOGIN

hasher = PasswordHasher()
_dummy = hasher.hash(secrets.token_hex(16))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def login(url, data):
    name, password = data.get("username"), data.get("password")
    if not all(isinstance(s, str) and s.strip() for s in (name, password)):
        raise ApiError(400, 'The key "password" | "username" must be provided.')
    if not LOGIN.fullmatch(name):
        raise ApiError(400, "Неправильный логин")
    with connect(url) as db:
        user = db.execute("""
            SELECT id, username, role, password_hash FROM users
            WHERE username=%s AND status='active'
        """, (name,)).fetchone()
    try:
        hasher.verify(user["password_hash"] if user else _dummy, password)
    except (VerifyMismatchError, UnicodeError):
        raise ApiError(401, "", "Invalid credentials.") from None
    if not user:
        raise ApiError(401, "", "Invalid credentials.")
    token = secrets.token_urlsafe(32)
    with connect(url) as db:
        db.execute("DELETE FROM sessions WHERE expires_at <= now()")
        db.execute("""
            INSERT INTO sessions(user_id,token_hash,expires_at)
            VALUES (%s,%s,now()+interval '24 hours')
        """, (user["id"], token_hash(token)))
    return {"id": user["id"], "username": name, "token": token, "roles": [user["role"]]}


def authenticate(url, token):
    if not token or len(token) > 256:
        raise forbidden()
    with connect(url) as db:
        user = db.execute("""
            SELECT u.id FROM sessions s JOIN users u ON s.user_id=u.id
            WHERE s.token_hash=%s AND s.expires_at > now() AND u.status='active'
        """, (token_hash(token),)).fetchone()
    if not user:
        raise forbidden()
    return user["id"]
