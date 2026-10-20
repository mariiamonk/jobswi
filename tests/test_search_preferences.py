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
