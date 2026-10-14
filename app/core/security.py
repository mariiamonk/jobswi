import hmac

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