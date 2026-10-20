from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_db
from main import app

def register_and_login(client, verification_emails):
    """Создаёт тестового пользователя, подтверждает email и входит."""

    email = "profile@example.com"

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "example-password-123",
        },
    )

    assert registration_response.status_code == 201

    verification = next(
        item
        for item in reversed(verification_emails)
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
    return login_response.json()["access_token"]


def test_create_profile_returns_created_profile(client, verification_emails):
    token = register_and_login(client, verification_emails)

    response = client.post(
        "/api/v1/profiles/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Maria"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "Maria"
    assert isinstance(data["id"], int)
    assert data["user_id"] == 1


def test_get_my_profile_returns_profile(client, verification_emails):
    token = register_and_login(client, verification_emails)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/profiles/me",
        headers=headers,
        json={"name": "Maria"},
    )

    response = client.get(
        "/api/v1/profiles/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Maria"


def test_create_profile_rejects_duplicate(client, verification_emails):
    token = register_and_login(client, verification_emails)
    headers = {"Authorization": f"Bearer {token}"}

    first_response = client.post(
        "/api/v1/profiles/me",
        headers=headers,
        json={"name": "Maria"},
    )

    second_response = client.post(
        "/api/v1/profiles/me",
        headers=headers,
        json={"name": "Another name"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_create_profile_rejects_missing_token(client):
    response = client.post(
        "/api/v1/profiles/me",
        json={"name": "Maria"},
    )

    assert response.status_code == 401


def test_get_profile_rejects_missing_token(client):
    response = client.get("/api/v1/profiles/me")

    assert response.status_code == 401


def test_get_my_profile_returns_404_when_profile_does_not_exist(client, verification_emails):
    token = register_and_login(client, verification_emails)
    response = client.get(
        "/api/v1/profiles/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404



def test_update_my_profile_changes_name(client, verification_emails):
    token = register_and_login(client, verification_emails)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/profiles/me",
        headers=headers,
        json={"name": "Maria"},
    )

    response = client.patch(
        "/api/v1/profiles/me",
        headers=headers,
        json={"name": "Anna"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Anna"


def test_update_my_profile_returns_404_when_profile_does_not_exist(client, verification_emails):
    token = register_and_login(client, verification_emails)

    response = client.patch(
        "/api/v1/profiles/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Anna"},
    )

    assert response.status_code == 404


def test_update_my_profile_rejects_missing_token(client):
    response = client.patch(
        "/api/v1/profiles/me",
        json={"name": "Anna"},
    )

    assert response.status_code == 401
