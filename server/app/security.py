"""Passwords, session tokens and rate limits."""

import hashlib
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import HTTPException, Request
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert

from app.db import get_engine
from app.models import RateLimit

_hasher = PasswordHasher()  # Argon2id with the library's defaults
# Checked when an email is unknown, so both cases take about the same time.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    try:
        _hasher.verify(stored_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return stored_hash is not None


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def sha256(value: str) -> str:
    # Enough for a session token of 256 random bits. Passwords need Argon2 instead.
    return hashlib.sha256(value.encode()).hexdigest()


def limit(name: str, who: str, hits: int, seconds: int) -> None:
    """Allow `hits` per fixed time window. Uses its own transaction, so a failed
    sign-in is counted even though the request itself is rolled back."""
    now = int(time.time())
    window = now - now % seconds
    row = insert(RateLimit).values(key=sha256(f"{name}:{who}"), window_start=window, hits=1)
    row = row.on_conflict_do_update(
        index_elements=["key", "window_start"], set_={"hits": RateLimit.hits + 1}
    ).returning(RateLimit.hits)
    with get_engine().begin() as connection:
        used = connection.execute(row).scalar_one()
        if used == 1:  # a new window: a good moment to remove old ones
            connection.execute(delete(RateLimit).where(RateLimit.window_start < now - 86400))
    if used > hits:
        raise HTTPException(
            429,
            "Too many attempts. Wait a little and try again.",
            headers={"Retry-After": str(window + seconds - now)},
        )


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
