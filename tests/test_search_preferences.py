def register_and_login(client, email):
    """Регистрирует тестового пользователя и возвращает токен."""

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "example-password-123",
        },
    )

    assert registration_response.status_code == 201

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
    """Создаёт настройку поиска и возвращает ответ API."""

    return client.post(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "position": position,
            "city_id": None,
            "salary_min": 100000,
            "salary_max": 180000,
            "experience": "between1And3",
            "work_format": "remote",
        },
    )


def test_create_search_preference_returns_created_preference(client):
    token = register_and_login(client, "first@example.com")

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


def test_get_search_preferences_returns_user_preferences(client):
    token = register_and_login(client, "first@example.com")

    create_preference(client, token, "Python-разработчик")
    create_preference(client, token, "Data Scientist")

    response = client.get(
        "/api/v1/search-preferences",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    positions = [item["position"] for item in response.json()]

    assert positions == ["Python-разработчик", "Data Scientist"]


def test_user_cannot_see_another_users_preferences(client):
    first_token = register_and_login(client, "first@example.com")
    second_token = register_and_login(client, "second@example.com")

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


def test_get_search_preferences_returns_empty_list(client):
    token = register_and_login(client, "first@example.com")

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


def test_create_search_preference_rejects_invalid_salary_range(client):
    token = register_and_login(client, "first@example.com")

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
