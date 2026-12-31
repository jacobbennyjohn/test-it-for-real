"""Sessions for both ways of signing in: a cookie for pages, a bearer token for the API."""

import hashlib
import secrets
from dataclasses import dataclass

import psycopg

from booknook.passwords import hash_password, verify_password
from booknook.rules import RuleError

# Checked when the username does not exist, so both failures take about as long.
_DUMMY_HASH = hash_password(secrets.token_urlsafe())


@dataclass(frozen=True)
class User:
    id: int
    username: str
    display_name: str
    role: str
    csrf_token: str

    @property
    def is_librarian(self) -> bool:
        return self.role == "librarian"


def _hash(token: str) -> str:
    """Only a hash of each token is stored, so a copy of the database signs nobody in."""
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(conn: psycopg.Connection, username: str, password: str, kind: str) -> str:
    """Return a new token. `kind` is 'web' or 'api'; one cannot be used as the other."""
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE username = %s",
        (username.replace("\x00", ""),),
    ).fetchone()
    if not verify_password(password, row["password_hash"] if row else _DUMMY_HASH) or not row:
        raise RuleError("invalid_credentials")
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, kind, csrf_token) VALUES (%s, %s, %s, %s)",
        (_hash(token), row["id"], kind, secrets.token_urlsafe(32)),
    )
    return token


def find_user(conn: psycopg.Connection, token: str, kind: str) -> User | None:
    row = conn.execute(
        "SELECT u.id, u.username, u.display_name, u.role, s.csrf_token "
        "FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.token_hash = %s AND s.kind = %s",
        (_hash(token), kind),
    ).fetchone()
    return User(**row) if row else None


def sign_out(conn: psycopg.Connection, token: str) -> None:
    conn.execute("DELETE FROM sessions WHERE token_hash = %s", (_hash(token),))
