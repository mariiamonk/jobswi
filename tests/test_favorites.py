from app.db.models import User, Vacancy
from test_search_preferences import register_and_login


def login_headers(client, verification_emails, email):
    token = register_and_login(client, email, verification_emails)
    return {"Authorization": f"Bearer {token}"}


def add_vacancy(test_database, external_id="favorite-1", is_open=True):
    with test_database() as db:
        vacancy = Vacancy(
            source="hh",
            external_id=external_id,
            name="Data Scientist",
            url="https://hh.ru/vacancy/123",
            employer_name="Test company",
            area_name="Москва",
            salary_from=100000,
            salary_currency="RUR",
            is_open=is_open,
        )
        db.add(vacancy)
        db.commit()
        return vacancy.id


def save_vacancy(client, headers, vacancy_id, decision="saved"):
    response = client.put(
        f"/api/v1/vacancies/{vacancy_id}/decision",
        headers=headers,
        json={"decision": decision},
    )
    assert response.status_code == 200


def test_favorites_only_returns_own_saved_vacancies(client, verification_emails, test_database):
    first = login_headers(client, verification_emails, "favorites-first@example.com")
    second = login_headers(client, verification_emails, "favorites-second@example.com")
    saved = add_vacancy(test_database, "first", is_open=False)
    skipped = add_vacancy(test_database, "second")
    other = add_vacancy(test_database, "third")
    save_vacancy(client, first, saved)
    save_vacancy(client, first, skipped, "skipped")
    save_vacancy(client, second, other)

    response = client.get("/api/v1/vacancies/favorites", headers=first)
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["id"] for item in items] == [saved]
    assert items[0]["status"] == "saved"
    assert items[0]["is_open"] is False
    assert items[0]["url"] == "https://hh.ru/vacancy/123"
    assert items[0]["salary_from"] == 100000


def test_favorite_status_is_saved(client, verification_emails, test_database):
    headers = login_headers(client, verification_emails, "favorites-status@example.com")
    vacancy_id = add_vacancy(test_database)
    save_vacancy(client, headers, vacancy_id)
    path = f"/api/v1/vacancies/favorites/{vacancy_id}"
    for status in ("planned", "applied", "waiting", "interview", "rejected", "offer", "saved"):
        response = client.patch(path, headers=headers, json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status
        response = client.get("/api/v1/vacancies/favorites", headers=headers)
        assert response.json()["items"][0]["status"] == status
    assert client.patch(path, headers=headers, json={"status": "invalid"}).status_code == 422


def test_delete_favorite_keeps_skipped_decision(client, verification_emails, test_database):
    from app.db.user_vacancy import UserVacancy
    from sqlalchemy import select

    headers = login_headers(client, verification_emails, "favorites-delete@example.com")
    vacancy_id = add_vacancy(test_database)
    save_vacancy(client, headers, vacancy_id)
    path = f"/api/v1/vacancies/favorites/{vacancy_id}"
    response = client.delete(path, headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/api/v1/vacancies/favorites", headers=headers).json()["items"] == []
    with test_database() as db:
        record = db.scalar(select(UserVacancy).where(UserVacancy.vacancy_id == vacancy_id))
        assert record.decision == "skipped"
        assert record.status is None
    assert client.delete(path, headers=headers).status_code == 404


def test_cannot_modify_another_users_favorite(client, verification_emails, test_database):
    owner = login_headers(client, verification_emails, "favorites-owner@example.com")
    other = login_headers(client, verification_emails, "favorites-other@example.com")
    vacancy_id = add_vacancy(test_database)
    save_vacancy(client, owner, vacancy_id)
    path = f"/api/v1/vacancies/favorites/{vacancy_id}"
    assert client.patch(path, headers=other, json={"status": "offer"}).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.get("/api/v1/vacancies/favorites", headers=owner).json()["items"][0]["status"] == "saved"


def test_favorites_requires_authentication(client):
    assert client.get("/api/v1/vacancies/favorites").status_code == 401
    assert client.patch("/api/v1/vacancies/favorites/1", json={"status": "saved"}).status_code == 401
    assert client.delete("/api/v1/vacancies/favorites/1").status_code == 401



def test_admin_hidden_vacancy_is_removed_from_favorites(
    client,
    verification_emails,
    test_database,
):
    user_headers = login_headers(client, verification_emails, "hidden-owner@example.com")
    admin_headers = login_headers(client, verification_emails, "hidden-admin@example.com")
    with test_database() as db:
        admin = db.query(User).filter(User.email == "hidden-admin@example.com").one()
        admin.role = "admin"
        db.commit()

    vacancy_id = add_vacancy(test_database, external_id="hidden-favorite")
    save_vacancy(client, user_headers, vacancy_id)

    hidden = client.delete(
        f"/api/v1/admin/vacancies/{vacancy_id}",
        headers=admin_headers,
    )
    assert hidden.status_code == 200
    assert client.get(
        "/api/v1/vacancies/favorites",
        headers=user_headers,
    ).json()["items"] == []
