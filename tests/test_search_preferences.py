def register_and_login(client, email, verification_emails):
    """Регистрирует пользователя, подтверждает email и входит."""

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

def create_preference(client, token, position):
    """Создаёт настройку поиска для тестового пользователя"""

    return client.post(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "position": position,
            "salary_min": 100000,
            "salary_max": 180000,
        },
    )

def test_create_search_preference_returns_created_preference(client, verification_emails):
    token = register_and_login(client, "first@example.com", verification_emails)

    response = create_preference(
        client,
        token,
        "Python-разработчик",
    )

    assert response.status_code == 201

    data = response.json()
    assert data["position"] == "Python-разработчик"
    assert data["salary_min"] == 100000
    assert data["salary_max"] == 180000
    assert data["is_active"] is True
    assert isinstance(data["id"], int)
    assert data["name"] is None
    assert data["city_name"] is None
    assert data["positions"] == []
    assert data["skills"] == []
    assert data["metro_stations"] == []
    assert data["schedules"] == []
    assert data["employment_types"] == []


def test_get_search_preferences_returns_user_preferences(client, verification_emails):
    token = register_and_login(client, "first@example.com", verification_emails)

    create_preference(client, token, "Python-разработчик")
    create_preference(client, token, "Data Scientist")

    response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    positions = [item["position"] for item in response.json()]

    assert positions == ["Python-разработчик", "Data Scientist"]


def test_user_cannot_see_another_users_preferences(client, verification_emails):
    first_token = register_and_login(client, "first@example.com", verification_emails)
    second_token = register_and_login(client, "second@example.com", verification_emails)

    create_preference(client, first_token, "Python-разработчик")
    create_preference(client, second_token, "Data Scientist")

    response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {first_token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["position"] == "Python-разработчик"


def test_get_search_preferences_returns_empty_list(client, verification_emails):
    token = register_and_login(client, "first@example.com", verification_emails)

    response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_create_search_preference_rejects_missing_token(client):
    response = client.post(
        "/api/v1/search-preferences",
        json={"position": "Python-разработчик"},
    )

    assert response.status_code == 401


def test_get_search_preferences_rejects_missing_token(client):
    response = client.get("/api/v1/search-preferences")

    assert response.status_code == 401


def test_create_search_preference_rejects_invalid_salary_range(client, verification_emails):
    token = register_and_login(client, "first@example.com", verification_emails)

    response = client.post(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "position": "Python-разработчик",
            "salary_min": 150000,
            "salary_max": 100000,
        },
    )

    assert response.status_code == 422

def test_update_search_preference_changes_only_provided_fields(
    client,
    verification_emails,
):
    token = register_and_login(
        client,
        "update@example.com",
        verification_emails,
    )
    created = create_preference(
        client,
        token,
        "Python-разработчик",
    )
    preference_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/search-preferences/{preference_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "position": "  ML Engineer  ",
            "city_id": "1",
            "is_active": False,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["position"] == "ML Engineer"
    assert data["city_id"] == "1"
    assert data["salary_min"] == 100000
    assert data["salary_max"] == 180000
    assert data["is_active"] is False


def test_update_search_preference_rejects_invalid_salary_range(
    client,
    verification_emails,
):
    token = register_and_login(
        client,
        "salary-update@example.com",
        verification_emails,
    )
    created = create_preference(
        client,
        token,
        "Python-разработчик",
    )
    preference_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/search-preferences/{preference_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"salary_min": 200000},
    )

    assert response.status_code == 422


def test_update_search_preference_rejects_missing_token(client):
    response = client.patch(
        "/api/v1/search-preferences/1",
        json={"position": "ML Engineer"},
    )

    assert response.status_code == 401


def test_update_search_preference_returns_404_for_another_user(
    client,
    verification_emails,
):
    first_token = register_and_login(
        client,
        "owner@example.com",
        verification_emails,
    )
    second_token = register_and_login(
        client,
        "another-user@example.com",
        verification_emails,
    )

    created = create_preference(
        client,
        first_token,
        "Python-разработчик",
    )
    preference_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/search-preferences/{preference_id}",
        headers={"Authorization": f"Bearer {second_token}"},
        json={"position": "ML Engineer"},
    )

    assert response.status_code == 404


def test_delete_search_preference_removes_owned_preference(
    client,
    verification_emails,
):
    token = register_and_login(
        client,
        "delete@example.com",
        verification_emails,
    )
    created = create_preference(
        client,
        token,
        "Python-разработчик",
    )
    preference_id = created.json()["id"]

    response = client.delete(
        f"/api/v1/search-preferences/{preference_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204

    list_response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert list_response.status_code == 200
    assert list_response.json() == []


def test_delete_search_preference_returns_404_for_another_user(
    client,
    verification_emails,
):
    first_token = register_and_login(
        client,
        "delete-owner@example.com",
        verification_emails,
    )
    second_token = register_and_login(
        client,
        "delete-other@example.com",
        verification_emails,
    )

    created = create_preference(
        client,
        first_token,
        "Python-разработчик",
    )
    preference_id = created.json()["id"]

    response = client.delete(
        f"/api/v1/search-preferences/{preference_id}",
        headers={"Authorization": f"Bearer {second_token}"},
    )

    assert response.status_code == 404


def test_delete_search_preference_rejects_missing_token(client):
    response = client.delete("/api/v1/search-preferences/1")

    assert response.status_code == 401

def test_create_extended_search_preference(
    client,
    verification_emails,
):
    token = register_and_login(
        client,
        "extended@example.com",
        verification_emails,
    )

    search_data = {
        "name": "Работа в IT",
        "position": "Data Scientist",
        "positions": ["Data Scientist", "Data Analyst"],
        "city_id": "1",
        "city_name": "Москва",
        "skills": ["Python", "SQL"],
        "metro_stations": [
            {"id": "test-station", "name": "Белорусская"},
        ],
        "schedules": ["flexible"],
        "employment_types": ["full"],
        "salary_min": 100000,
    }

    response = client.post(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
        json=search_data,
    )

    assert response.status_code == 201

    data = response.json()

    for field, value in search_data.items():
        assert data[field] == value

    response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    saved_preference = response.json()[0]

    for field, value in search_data.items():
        assert saved_preference[field] == value


def test_create_and_update_extended_preference(
    client,
    verification_emails,
):
    token = register_and_login(
        client,
        "extended@example.com",
        verification_emails,
    )

    headers = {"Authorization": f"Bearer {token}"}

    search_data = {
        "name": "Работа в IT",
        "position": "Data Scientist",
        "positions": ["Data Scientist", "Data Analyst"],
        "city_id": "1",
        "city_name": "Москва",
        "skills": ["Python", "SQL"],
        "metro_stations": [
            {"id": "test-station", "name": "Белорусская"},
        ],
        "schedules": ["flexible"],
        "employment_types": ["full"],
        "priority_order": ["metro", "skills", "salary"],
    }

    response = client.post(
        "/api/v1/search-preferences",
        headers=headers,
        json=search_data,
    )

    assert response.status_code == 201

    data = response.json()
    preference_id = data["id"]

    for field, value in search_data.items():
        assert data[field] == value

    response = client.patch(
        f"/api/v1/search-preferences/{preference_id}",
        headers=headers,
        json={
            "name": "Поиск стажировки",
            "skills": ["Python", "SQL", "Pandas"],
            "priority_order": ["skills", "salary", "metro"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "Поиск стажировки"
    assert data["skills"] == ["Python", "SQL", "Pandas"]
    assert data["city_name"] == "Москва"
    assert data["positions"] == ["Data Scientist", "Data Analyst"]

    response = client.get(
        "/api/v1/search-preferences",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()[0] == data

    assert data["priority_order"] == [
    "skills",
    "salary",
    "metro",
]