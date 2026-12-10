from sqlalchemy import select

from app.db.models import RefreshToken, User


def register_and_login(client, verification_emails, email):
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "example-password-123",
            "name": email.split("@")[0],
        },
    )
    assert registration.status_code == 201

    verification = client.get(
        "/api/v1/auth/verify-email",
        params={"token": verification_emails[-1]["token"]},
    )
    assert verification.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "example-password-123",
        },
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def make_admin(test_database, email):
    with test_database() as db:
        user = db.scalar(select(User).where(User.email == email))
        user.role = "admin"
        db.commit()


def test_admin_api_requires_admin_role(client, verification_emails):
    user_token = register_and_login(
        client,
        verification_emails,
        "regular@example.com",
    )

    without_token = client.get("/api/v1/admin/dashboard")
    regular_user = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert without_token.status_code == 401
    assert regular_user.status_code == 403


def test_admin_dashboard_returns_project_statistics(
    client,
    verification_emails,
    test_database,
):
    admin_token = register_and_login(
        client,
        verification_emails,
        "admin@example.com",
    )
    register_and_login(
        client,
        verification_emails,
        "member@example.com",
    )
    make_admin(test_database, "admin@example.com")

    response = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "total_users": 2,
        "active_users": 2,
        "blocked_users": 0,
        "total_vacancies": 0,
        "open_vacancies": 0,
        "total_searches": 0,
    }


def test_admin_can_search_users_and_block_account(
    client,
    verification_emails,
    test_database,
):
    admin_token = register_and_login(
        client,
        verification_emails,
        "admin@example.com",
    )
    member_token = register_and_login(
        client,
        verification_emails,
        "member@example.com",
    )
    make_admin(test_database, "admin@example.com")

    headers = {"Authorization": f"Bearer {admin_token}"}
    search_response = client.get(
        "/api/v1/admin/users",
        params={"q": "member@", "page": 1, "per_page": 10},
        headers=headers,
    )

    assert search_response.status_code == 200
    assert search_response.json()["total"] == 1
    assert search_response.json()["items"][0]["email"] == "member@example.com"

    member_id = search_response.json()["items"][0]["id"]
    block_response = client.patch(
        f"/api/v1/admin/users/{member_id}/status",
        headers=headers,
        json={"is_active": False},
    )

    assert block_response.status_code == 200
    assert block_response.json()["is_active"] is False

    blocked_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "member@example.com",
            "password": "example-password-123",
        },
    )

    assert blocked_me.status_code == 403
    assert blocked_login.status_code == 403

    with test_database() as db:
        tokens = db.scalars(
            select(RefreshToken).where(RefreshToken.user_id == member_id)
        ).all()
        assert tokens
        assert all(token.revoked_at is not None for token in tokens)


def test_admin_cannot_block_self_or_another_admin(
    client,
    verification_emails,
    test_database,
):
    admin_token = register_and_login(
        client,
        verification_emails,
        "admin@example.com",
    )
    second_admin_token = register_and_login(
        client,
        verification_emails,
        "second-admin@example.com",
    )
    make_admin(test_database, "admin@example.com")
    make_admin(test_database, "second-admin@example.com")

    headers = {"Authorization": f"Bearer {admin_token}"}
    users_response = client.get("/api/v1/admin/users", headers=headers)
    users = {item["email"]: item["id"] for item in users_response.json()["items"]}

    block_self = client.patch(
        f"/api/v1/admin/users/{users['admin@example.com']}/status",
        headers=headers,
        json={"is_active": False},
    )
    block_admin = client.patch(
        f"/api/v1/admin/users/{users['second-admin@example.com']}/status",
        headers=headers,
        json={"is_active": False},
    )

    assert block_self.status_code == 400
    assert block_admin.status_code == 400
    assert second_admin_token


def make_superadmin(test_database, email):
    with test_database() as db:
        user = db.scalar(select(User).where(User.email == email))
        user.role = "superadmin"
        db.commit()


def test_superadmin_can_assign_and_revoke_admin_role(
    client,
    verification_emails,
    test_database,
):
    superadmin_token = register_and_login(
        client,
        verification_emails,
        "root@example.com",
    )
    register_and_login(
        client,
        verification_emails,
        "new-admin@example.com",
    )
    make_superadmin(test_database, "root@example.com")

    headers = {"Authorization": f"Bearer {superadmin_token}"}
    users_response = client.get("/api/v1/admin/users", headers=headers)
    target_id = next(
        user["id"]
        for user in users_response.json()["items"]
        if user["email"] == "new-admin@example.com"
    )

    promote_response = client.patch(
        f"/api/v1/admin/users/{target_id}/role",
        headers=headers,
        json={"role": "admin"},
    )
    assert promote_response.status_code == 200
    assert promote_response.json()["role"] == "admin"

    demote_response = client.patch(
        f"/api/v1/admin/users/{target_id}/role",
        headers=headers,
        json={"role": "user"},
    )
    assert demote_response.status_code == 200
    assert demote_response.json()["role"] == "user"


def test_regular_admin_cannot_change_user_roles(
    client,
    verification_emails,
    test_database,
):
    admin_token = register_and_login(
        client,
        verification_emails,
        "admin@example.com",
    )
    register_and_login(
        client,
        verification_emails,
        "member@example.com",
    )
    make_admin(test_database, "admin@example.com")

    headers = {"Authorization": f"Bearer {admin_token}"}
    users_response = client.get("/api/v1/admin/users", headers=headers)
    target_id = next(
        user["id"]
        for user in users_response.json()["items"]
        if user["email"] == "member@example.com"
    )

    response = client.patch(
        f"/api/v1/admin/users/{target_id}/role",
        headers=headers,
        json={"role": "admin"},
    )

    assert response.status_code == 403
