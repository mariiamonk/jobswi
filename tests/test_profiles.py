import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_db
from main import app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    testing_session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session_local()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register_and_login(client):
    """Создаёт тестового пользователя и возвращает его токен."""

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "example-password-123",
        },
    )

    assert registration_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "profile@example.com",
            "password": "example-password-123",
        },
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def test_create_profile_returns_created_profile(client):
    token = register_and_login(client)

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


def test_get_my_profile_returns_profile(client):
    token = register_and_login(client)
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


def test_create_profile_rejects_duplicate(client):
    token = register_and_login(client)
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


def test_get_my_profile_returns_404_when_profile_does_not_exist(client):
    token = register_and_login(client)

    response = client.get(
        "/api/v1/profiles/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404



def test_update_my_profile_changes_name(client):
    token = register_and_login(client)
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


def test_update_my_profile_returns_404_when_profile_does_not_exist(client):
    token = register_and_login(client)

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
