import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_db
from main import app


@pytest.fixture
def test_database():
    """Создаёт изолированную тестовую базу данных."""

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

    try:
        yield testing_session_local
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(test_database):
    """Создаёт тестовый HTTP-клиент приложения."""

    def override_get_db():
        db = test_database()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def verification_emails(monkeypatch):
    """Подменяет отправку писем и сохраняет токены для тестов"""

    sent_emails = []

    def fake_send_verification_email(to_email: str, token: str):
        sent_emails.append(
            {
                "email": to_email,
                "token": token,
            }
        )

    monkeypatch.setattr(
        "app.api.v1.auth.send_verification_email",
        fake_send_verification_email,
    )

    return sent_emails


@pytest.fixture
def password_reset_emails(monkeypatch):
    """Перехватывает письма для восстановления пароля в тестах."""

    sent_emails = []

    def fake_send_password_reset_email(to_email: str, token: str):
        sent_emails.append(
            {
                "email": to_email,
                "token": token,
            }
        )

    monkeypatch.setattr(
        "app.api.v1.auth.send_password_reset_email",
        fake_send_password_reset_email,
    )

    return sent_emails


@pytest.fixture(autouse=True)
def offline_vectors(monkeypatch):
    """Keep regular API tests reproducible with or without a locally installed model."""
    from app.services import semantic
    monkeypatch.setattr(semantic, 'model', lambda: None)
    monkeypatch.setattr(semantic, '_cache', semantic.OrderedDict())


@pytest.fixture(autouse=True)
def offline_providers(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, 'trudvsem_enabled', False)
    monkeypatch.setattr(settings, 'habr_enabled', False)
    monkeypatch.setattr(settings, 'geekjob_enabled', False)
    monkeypatch.setattr(settings, 'superjob_key', '')
