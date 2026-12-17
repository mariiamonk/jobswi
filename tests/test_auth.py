from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, RefreshToken
from app.core.security import hash_token
from app.db.session import get_db
from main import app

from datetime import datetime, timedelta, timezone
import jwt
from app.core.config import settings

def test_register_user_returns_created_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@example.com",
            "password": "example-password-123",
            "name": "Maria"
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "new@example.com"
    assert data["role"] == "user"
    assert data["name"] == "Maria"
    assert "password" not in data
    assert "password_hash" not in data

def test_register_user_without_name(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "without-name@example.com",
            "password": "example-password-123",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] is None

def test_register_user_rejects_duplicate_email(client):
    user_data = {
        "email": "new@example.com",
        "password": "example-password-123",
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )
    second_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_user_rejects_invalid_email(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "example-password-123",
        },
    )

    assert response.status_code == 422


def test_register_user_rejects_short_password(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_login_returns_access_token(client, verification_emails):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "example-password-123",
        },
    )

    verify_response = client.get(
        "/api/v1/auth/verify-email",
        params={"token": verification_emails[0]["token"]},
    )
    assert verify_response.status_code == 200

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "example-password-123",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert data["access_token"]


def test_login_rejects_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrong-password@example.com",
            "password": "example-password-123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrong-password@example.com",
            "password": "wrong-password-456",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Неверный email или пароль"


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "example-password-123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Неверный email или пароль"


def test_me_rejects_missing_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_me_rejects_expired_token(client):
    expired_token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_me_returns_current_user(client, verification_emails):
    user_data = {
        "email": "me@example.com",
        "password": "example-password-123",
    }

    register_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )
    assert register_response.status_code == 201

    verify_response = client.get(
        "/api/v1/auth/verify-email",
        params={"token": verification_emails[0]["token"]},
    )
    assert verify_response.status_code == 200

    login_response = client.post(
        "/api/v1/auth/login",
        json=user_data,
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == register_response.json()["id"]
    assert data["email"] == user_data["email"]
    assert data["role"] == "user"
    assert "password_hash" not in data

def test_login_rejects_unverified_email(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "unverified@example.com",
            "password": "example-password-123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unverified@example.com",
            "password": "example-password-123",
        },
    )

    assert response.status_code == 403


def test_verify_email_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/auth/verify-email",
        params={"token": "invalid-token"},
    )

    assert response.status_code == 400

def _verified_user_login(client, verification_emails, email):
    """Регистрирует пользователя, подтверждает email и выполняет вход."""

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "example-password-123",
        },
    )
    assert register_response.status_code == 201

    verification = next(
        item
        for item in verification_emails
        if item["email"] == email
    )

    verify_response = client.get(
        "/api/v1/auth/verify-email",
        params={"token": verification["token"]},
    )
    assert verify_response.status_code == 200

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "example-password-123",
        },
    )
    assert login_response.status_code == 200

    return login_response

def test_refresh_rotates_tokens(
    client,
    verification_emails,
    test_database,
):
    login_response = _verified_user_login(
        client,
        verification_emails,
        "refresh-success@example.com",
    )

    old_token = login_response.cookies.get("jobswi_refresh_token")
    assert old_token

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]

    new_token = response.cookies.get("jobswi_refresh_token")
    assert new_token
    assert new_token != old_token

    assert "httponly" in response.headers["set-cookie"].lower()

    db = test_database()

    try:
        old_record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(old_token)
            )
        )
        new_record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(new_token)
            )
        )

        assert old_record is not None
        assert old_record.revoked_at is not None

        assert new_record is not None
        assert new_record.revoked_at is None

        assert old_record.family_id == new_record.family_id
    finally:
        db.close()

def test_refresh_rejects_missing_cookie(client):
    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
    assert response.json()["detail"] == "Отсутствует refresh token"

def test_refresh_rejects_expired_token(
    client,
    verification_emails,
    test_database,
):
    login_response = _verified_user_login(
        client,
        verification_emails,
        "refresh-expired@example.com",
    )

    token = login_response.cookies.get("jobswi_refresh_token")
    assert token

    db = test_database()

    try:
        record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(token)
            )
        )
        assert record is not None

        record.expires_at = datetime.now(timezone.utc) - timedelta(
            seconds=1
        )
        db.commit()
    finally:
        db.close()

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Срок действия refresh token истёк"
    )

def test_refresh_reuse_revokes_token_family(
    client,
    verification_emails,
    test_database,
):
    login_response = _verified_user_login(
        client,
        verification_emails,
        "refresh-reuse@example.com",
    )

    old_token = login_response.cookies.get("jobswi_refresh_token")
    assert old_token

    first_response = client.post("/api/v1/auth/refresh")
    assert first_response.status_code == 200

    new_token = first_response.cookies.get("jobswi_refresh_token")
    assert new_token
    assert new_token != old_token

    client.cookies.set(
        "jobswi_refresh_token",
        old_token,
        domain="testserver.local",
        path="/api/v1/auth",
    )

    replay_response = client.post("/api/v1/auth/refresh")

    assert replay_response.status_code == 401
    assert replay_response.json()["detail"] == (
        "Refresh token уже использован. Войдите заново."
    )

    db = test_database()

    try:
        new_record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(new_token)
            )
        )

        assert new_record is not None
        assert new_record.revoked_at is not None
    finally:
        db.close()


def test_logout_revokes_refresh_token(
    client,
    verification_emails,
    test_database,
):
    login_response = _verified_user_login(
        client,
        verification_emails,
        "logout@example.com",
    )

    refresh_token = login_response.cookies.get("jobswi_refresh_token")
    assert refresh_token

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Вы вышли из системы"
    assert "jobswi_refresh_token" in response.headers["set-cookie"]
    assert "max-age=0" in response.headers["set-cookie"].lower()

    db = test_database()

    try:
        token_record = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(refresh_token)
            )
        )

        assert token_record is not None
        assert token_record.revoked_at is not None
    finally:
        db.close()

    refresh_response = client.post("/api/v1/auth/refresh")

    assert refresh_response.status_code == 401



def test_password_reset_request_does_not_reveal_if_account_exists(
    client,
    verification_emails,
    password_reset_emails,
):
    email = "reset-request@example.com"
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "old-password-123",
        },
    )
    assert register_response.status_code == 201

    verification = next(
        item for item in verification_emails if item["email"] == email
    )
    verify_response = client.get(
        "/api/v1/auth/verify-email",
        params={"token": verification["token"]},
    )
    assert verify_response.status_code == 200

    existing_response = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": email},
    )
    unknown_response = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "unknown-reset@example.com"},
    )

    assert existing_response.status_code == 202
    assert unknown_response.status_code == 202
    assert existing_response.json() == unknown_response.json()
    assert len(password_reset_emails) == 1
    assert password_reset_emails[0]["email"] == email


def test_password_reset_changes_password_and_revokes_old_sessions(
    client,
    verification_emails,
    password_reset_emails,
):
    email = "reset-complete@example.com"
    old_password = "old-password-123"
    new_password = "new-password-456"

    login_response = _verified_user_login(
        client,
        verification_emails,
        email,
    )
    old_access_token = login_response.json()["access_token"]
    old_refresh_token = login_response.cookies.get("jobswi_refresh_token")
    assert old_refresh_token

    request_response = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": email},
    )
    assert request_response.status_code == 202
    assert len(password_reset_emails) == 1

    reset_token = password_reset_emails[0]["token"]
    confirm_response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": new_password,
        },
    )

    assert confirm_response.status_code == 200
    assert "max-age=0" in confirm_response.headers["set-cookie"].lower()

    old_access_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {old_access_token}"},
    )
    assert old_access_response.status_code == 401

    # Проверяем серверный отзыв токена даже после очистки cookie в браузере.
    client.cookies.set(
        "jobswi_refresh_token",
        old_refresh_token,
        path="/api/v1/auth",
    )
    old_refresh_response = client.post("/api/v1/auth/refresh")
    assert old_refresh_response.status_code == 401

    old_login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": old_password},
    )
    assert old_login_response.status_code == 401

    new_login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": new_password},
    )
    assert new_login_response.status_code == 200


def test_password_reset_token_can_be_used_only_once(
    client,
    verification_emails,
    password_reset_emails,
):
    email = "reset-once@example.com"
    _verified_user_login(client, verification_emails, email)

    client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": email},
    )
    token = password_reset_emails[0]["token"]

    first_response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": token,
            "new_password": "new-password-456",
        },
    )
    second_response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": token,
            "new_password": "another-password-789",
        },
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400


def test_password_reset_rejects_expired_token(
    client,
    verification_emails,
    password_reset_emails,
    test_database,
):
    email = "reset-expired@example.com"
    _verified_user_login(client, verification_emails, email)

    client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": email},
    )
    token = password_reset_emails[0]["token"]

    db = test_database()
    try:
        from app.db.models import User

        user = db.query(User).filter(User.email == email).one()
        user.password_reset_expires_at = (
            datetime.now(timezone.utc) - timedelta(seconds=1)
        )
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": token,
            "new_password": "new-password-456",
        },
    )

    assert response.status_code == 400
    assert "срок её действия истёк" in response.json()["detail"]


def test_password_reset_rejects_invalid_token(client):
    response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": "not-a-valid-reset-token",
            "new_password": "new-password-456",
        },
    )

    assert response.status_code == 400


def test_password_reset_rejects_short_new_password(client):
    response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "token": "any-token",
            "new_password": "short",
        },
    )

    assert response.status_code == 422
