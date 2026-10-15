from sqlalchemy import select
from datetime import datetime, timezone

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

def test_get_saved_vacancies_returns_saved_records(
    client,
    test_database,
):
    """Проверяет получение вакансий из базы данных."""

    with test_database() as db:
        db.add_all(
            [
                Vacancy(
                    source="hh",
                    external_id="101",
                    name="Python Developer",
                    url="https://hh.ru/vacancy/101",
                    is_open=True,
                ),
                Vacancy(
                    source="hh",
                    external_id="102",
                    name="Data Scientist",
                    url="https://hh.ru/vacancy/102",
                    is_open=True,
                ),
            ]
        )
        db.commit()

    response = client.get("/api/v1/vacancies/saved")

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["page"] == 0
    assert data["per_page"] == 10

    names = {item["name"] for item in data["items"]}
    assert names == {"Python Developer", "Data Scientist"}


def test_get_saved_vacancies_pagination(
    client,
    test_database,
):
    """Проверяет, что пагинация возвращает нужную часть списка."""

    with test_database() as db:
        db.add_all(
            [
                Vacancy(
                    source="hh",
                    external_id=str(index),
                    name=f"Developer {index}",
                    url=f"https://hh.ru/vacancy/{index}",
                    is_open=True,
                )
                for index in range(1, 4)
            ]
        )
        db.commit()

    first_response = client.get(
        "/api/v1/vacancies/saved",
        params={"page": 0, "per_page": 2},
    )
    second_response = client.get(
        "/api/v1/vacancies/saved",
        params={"page": 1, "per_page": 2},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_items = first_response.json()["items"]
    second_items = second_response.json()["items"]

    assert len(first_items) == 2
    assert len(second_items) == 1

    first_ids = {item["external_id"] for item in first_items}
    second_ids = {item["external_id"] for item in second_items}

    assert first_ids.isdisjoint(second_ids)


def test_get_saved_vacancies_excludes_closed_records(
    client,
    test_database,
):
    """Проверяет, что закрытые вакансии не попадают в выдачу."""

    with test_database() as db:
        db.add_all(
            [
                Vacancy(
                    source="hh",
                    external_id="201",
                    name="Open vacancy",
                    url="https://hh.ru/vacancy/201",
                    is_open=True,
                ),
                Vacancy(
                    source="hh",
                    external_id="202",
                    name="Closed vacancy",
                    url="https://hh.ru/vacancy/202",
                    is_open=False,
                ),
            ]
        )
        db.commit()

    response = client.get("/api/v1/vacancies/saved")

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["name"] == "Open vacancy"


def test_get_saved_vacancies_returns_empty_list(
    client,
):
    """Проверяет ответ при отсутствии вакансий в базе."""

    response = client.get("/api/v1/vacancies/saved")

    assert response.status_code == 200
    assert response.json()["items"] == []

def test_get_saved_vacancies_orders_by_publication_date(
    client,
    test_database,
):
    """Проверяет сортировку вакансий от новых к старым."""

    with test_database() as db:
        db.add_all(
            [
                Vacancy(
                    source="hh",
                    external_id="301",
                    name="Older vacancy",
                    url="https://hh.ru/vacancy/301",
                    published_at=datetime(
                        2026, 1, 10, tzinfo=timezone.utc
                    ),
                    is_open=True,
                ),
                Vacancy(
                    source="hh",
                    external_id="302",
                    name="Newer vacancy",
                    url="https://hh.ru/vacancy/302",
                    published_at=datetime(
                        2026, 2, 10, tzinfo=timezone.utc
                    ),
                    is_open=True,
                ),
            ]
        )
        db.commit()

    response = client.get("/api/v1/vacancies/saved")

    assert response.status_code == 200

    items = response.json()["items"]

    assert items[0]["name"] == "Newer vacancy"
    assert items[1]["name"] == "Older vacancy"
