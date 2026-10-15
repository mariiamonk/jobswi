from sqlalchemy import select

from app.api.v1 import vacancies
from app.db.models import Vacancy


def test_get_vacancies_saves_results(
    client,
    test_database,
    monkeypatch,
):
    """Проверяет поиск вакансий и сохранение в тестовую БД."""

    def fake_search_vacancies(
        text,
        area=None,
        page=0,
        per_page=10,
    ):
        return {
            "found": 1,
            "items": [
                {
                    "id": "123",
                    "name": "Python Developer",
                    "alternate_url": "https://hh.ru/vacancy/123",
                    "employer": {"name": "Example"},
                    "area": {"name": "Москва"},
                }
            ],
        }

    monkeypatch.setattr(
        vacancies,
        "search_vacancies",
        fake_search_vacancies,
    )

    response = client.get(
        "/api/v1/vacancies",
        params={"text": "Python"},
    )

    assert response.status_code == 200
    assert response.json()["found"] == 1

    with test_database() as db:
        saved_vacancies = db.scalars(
            select(Vacancy)
        ).all()

        assert len(saved_vacancies) == 1
        assert saved_vacancies[0].source == "hh"
        assert saved_vacancies[0].external_id == "123"
        assert saved_vacancies[0].name == "Python Developer"
        assert saved_vacancies[0].employer_name == "Example"


def test_get_vacancies_updates_existing_record(
    client,
    test_database,
    monkeypatch,
):
    """Повторный запрос обновляет вакансию, а не дублирует её."""

    def fake_search_vacancies(
        text,
        area=None,
        page=0,
        per_page=10,
    ):
        return {
            "found": 1,
            "items": [
                {
                    "id": "123",
                    "name": "Updated Python Developer",
                    "alternate_url": "https://hh.ru/vacancy/123",
                }
            ],
        }

    monkeypatch.setattr(
        vacancies,
        "search_vacancies",
        fake_search_vacancies,
    )

    first_response = client.get(
        "/api/v1/vacancies",
        params={"text": "Python"},
    )
    assert first_response.status_code == 200

    with test_database() as db:
        original = db.scalar(select(Vacancy))
        original_id = original.id
        original_created_at = original.created_at

    second_response = client.get(
        "/api/v1/vacancies",
        params={"text": "Python"},
    )
    assert second_response.status_code == 200

    with test_database() as db:
        saved_vacancies = db.scalars(
            select(Vacancy)
        ).all()

        assert len(saved_vacancies) == 1
        assert saved_vacancies[0].id == original_id
        assert saved_vacancies[0].created_at == original_created_at
        assert saved_vacancies[0].name == "Updated Python Developer"