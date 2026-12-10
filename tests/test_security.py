from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

def test_hash_password_returns_argon2id_hash():
    password_hash = hash_password("test-password-123")

    assert password_hash.startswith("$argon2id$")


def test_verify_password_accepts_correct_password():
    password = "test-password-123"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_verify_password_rejects_wrong_password():
    password_hash = hash_password("test-password-123")

    assert verify_password("wrong-password", password_hash) is False


def test_verify_password_rejects_invalid_hash():
    assert verify_password("test-password-123", "not-a-valid-hash") is False

def test_create_access_token_contains_user_id_and_expiration():
    token = create_access_token(123)

    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )

    assert payload["sub"] == "123"
    assert payload["ver"] == 0
    assert "exp" in payload

def test_decode_access_token_returns_payload():
    token = create_access_token(123)

    payload = decode_access_token(token)

    assert payload["sub"] == "123"
    assert "exp" in payload


def test_decode_access_token_rejects_invalid_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not-a-valid-token")


def test_decode_access_token_rejects_expired_token():
    expired_token = jwt.encode(
        {
            "sub": "123",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)