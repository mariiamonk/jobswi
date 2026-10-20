from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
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