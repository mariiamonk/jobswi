import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher, Type

from argon2.exceptions import (
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)

from app.core.config import settings


password_hasher = PasswordHasher(
    type=Type.ID,
)


def _prepare_password(password: str) -> str:
    """Добавляет pepper к паролю перед хешированием"""
    return hmac.digest(
        settings.password_pepper.encode("utf-8"),
        password.encode("utf-8"),
        "sha256",
    ).hex()


def hash_password(password: str) -> str:
    """Возвращает хеш пароля с использованием pepper"""
    prepared_password = _prepare_password(password)
    return password_hasher.hash(prepared_password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль относительно хеша"""
    prepared_password = _prepare_password(password)

    try:
        return password_hasher.verify(
            password_hash,
            prepared_password,
        )
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: int, auth_version: int = 0, family: str | None = None) -> str:
    """Создаёт JWT-токен для пользователя с версией авторизации."""
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "exp": expires_at,
        "token_type": "access",
        "ver": auth_version,
        "sid": family,
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm,
    )


def decode_access_token(token: str) -> dict:
    """Проверяет JWT и возвращает данные из него."""
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )

    if payload.get("token_type") != "access":
        raise jwt.InvalidTokenError("Неверный тип токена")

    return payload

def create_refresh_token() -> str:
    """Создаёт криптографически случайный refresh token."""
    return secrets.token_urlsafe(32)

def hash_token(token: str) -> str:
    """Возвращает SHA-256 хеш случайного одноразового токена"""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
