"""Password hashing (Argon2id) and JWT token helpers for RoadCare AI."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import get_settings

# Uses Argon2id (via pwdlib[argon2]) — memory-hard, modern password hashing
password_hasher = PasswordHash.recommended()


class TokenVerificationError(Exception):
    """Raised when a JWT access token is invalid, malformed, or expired."""

    pass


def _get_signing_secret() -> str:
    """Return the JWT signing secret and refuse weak placeholder values."""
    settings = get_settings()
    secret = settings.jwt_secret_key.strip()
    if not secret or secret.startswith("CHANGE_ME") or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY in backend/.env is missing or too weak. "
            "Set a strong random secret (>= 32 characters)."
        )
    return secret


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored Argon2id hash."""
    try:
        return password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    *,
    user_id: int,
    role: str,
    email: str,
    expires_minutes: int | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token.

    Returns (encoded_token, expires_in_minutes).
    """
    settings = get_settings()
    ttl_minutes = expires_minutes or settings.access_token_expire_minutes
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ttl_minutes)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "email": email,
        "type": "access",
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(
        payload,
        _get_signing_secret(),
        algorithm=settings.jwt_algorithm,
    )
    return token, ttl_minutes


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and verify a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            _get_signing_secret(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "type", "role"]},
        )
    except ExpiredSignatureError as exc:
        raise TokenVerificationError("Access token has expired.") from exc
    except InvalidTokenError as exc:
        raise TokenVerificationError("Invalid access token.") from exc

    if payload.get("type") != "access":
        raise TokenVerificationError("Invalid token type.")

    try:
        int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise TokenVerificationError("Invalid token subject.") from exc

    return payload
