from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Vacancy
from app.services.vacancy_service import save_vacancies


def create_test_session():
    """Создаёт временную SQLite-базу для теста."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    session_local = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    return engine, session_local()


def test_save_new_vacancy():
    engine, db = create_test_session()

    try:
        items = [
            {
                "id": "123",
                "name": "Python Developer",
                "alternate_url": "https://hh.ru/vacancy/123",
                "description": "Разработка на Python",
                "employer": {"name": "Example"},
                "area": {"name": "Москва"},
                "salary": {
                    "from": 100000,
                    "to": 150000,
                    "currency": "RUR",
                    "gross": False,
                },
                "experience": {"name": "От 1 года до 3 лет"},
                "employment": {"name": "Полная занятость"},
                "schedule": {"name": "Полный день"},
                "published_at": "2026-10-15T09:00:00+0300",
                "archived": False,
            }
        ]

        saved_count = save_vacancies(db, items)

        vacancy = db.scalar(select(Vacancy))

        assert saved_count == 1
        assert vacancy is not None
        assert vacancy.source == "hh"
        assert vacancy.external_id == "123"
        assert vacancy.name == "Python Developer"
        assert vacancy.employer_name == "Example"
        assert vacancy.area_name == "Москва"
        assert vacancy.salary_from == 100000
        assert vacancy.salary_to == 150000
        assert vacancy.salary_currency == "RUR"
        assert vacancy.is_open is True
        assert vacancy.fetched_at is not None

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_save_same_vacancy_updates_existing_record():
    engine, db = create_test_session()

    try:
        original = {
            "id": "123",
            "name": "Junior Python Developer",
            "alternate_url": "https://hh.ru/vacancy/123",
        }

        save_vacancies(db, [original])

        vacancy = db.scalar(select(Vacancy))
        original_id = vacancy.id
        original_created_at = vacancy.created_at

        updated = {
            "id": "123",
            "name": "Python Developer",
            "alternate_url": "https://hh.ru/vacancy/123",
            "salary": {
                "from": 120000,
                "to": 180000,
                "currency": "RUR",
                "gross": True,
            },
        }

        saved_count = save_vacancies(db, [updated])

        vacancies = db.scalars(select(Vacancy)).all()
        vacancy = vacancies[0]

        assert saved_count == 1
        assert len(vacancies) == 1
        assert vacancy.id == original_id
        assert vacancy.created_at == original_created_at
        assert vacancy.name == "Python Developer"
        assert vacancy.salary_from == 120000
        assert vacancy.salary_to == 180000
        assert vacancy.salary_gross is True

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_save_vacancy_without_salary():
    engine, db = create_test_session()

    try:
        items = [
            {
                "id": "456",
                "name": "Intern Python Developer",
                "alternate_url": "https://hh.ru/vacancy/456",
                "salary": None,
            }
        ]

        saved_count = save_vacancies(db, items)
        vacancy = db.scalar(select(Vacancy))

        assert saved_count == 1
        assert vacancy is not None
        assert vacancy.salary_from is None
        assert vacancy.salary_to is None
        assert vacancy.salary_currency is None

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_save_vacancy_skips_missing_required_fields():
    engine, db = create_test_session()

    try:
        items = [
            {"id": "789", "name": "Vacancy without URL"},
            {
                "name": "Vacancy without ID",
                "alternate_url": "https://hh.ru/vacancy/789",
            },
        ]

        saved_count = save_vacancies(db, items)

        assert saved_count == 0
        assert db.scalar(select(Vacancy)) is None

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()