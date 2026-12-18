import pytest
from app.core.password_policy import check_new_password

API = "/api/v1/auth/"
HTML = {"Accept": "text/html,application/xhtml+xml"}
EMAIL = "letters@example.com"


@pytest.mark.parametrize("password", [
    "1234567891011", "Password123!", "пароль123456", "a" * 24,
    "Qwerty123456", "tiny9", "12345678901234567890", "x" * 129,
])
def test_weak_password(client, verification_emails, password):
    r = client.post(API + "register", json={"email": EMAIL, "password": password})
    assert r.status_code == 422
    assert password not in r.text
    assert not verification_emails


def test_long_phrase():
    check_new_password("брусника снегирь корица маяк", EMAIL)
    check_new_password("abcdefgh1234-Яйцо!$" * 5 + "g6Vm!rxJT", EMAIL)


def test_browser_link_and_reset(client, verification_emails, password_reset_emails):
    account = {"email": EMAIL, "password": "Rain-Cedar-87-Lighthouse"}
    assert client.post(API + "register", json=account).status_code == 201
    token = verification_emails[0]["token"]
    for result in ("success", "invalid"):
        r = client.get(API + "verify-email", params={"token": token},
                       headers=HTML, follow_redirects=False)
        assert r.status_code == 303
        assert r.headers["location"] == "/login?verification=" + result
        assert r.headers["referrer-policy"] == "no-referrer"
        assert token not in r.text
    assert client.post(API + "login", json=account).status_code == 200
    client.post(API + "password-reset/request", json={"email": EMAIL})
    data = {"token": password_reset_emails[0]["token"], "new_password": "1234567891011"}
    assert client.post(API + "password-reset/confirm", json=data).status_code == 422
    data["new_password"] = "Dune27!wind-silent-Boat"
    assert client.post(API + "password-reset/confirm", json=data).status_code == 200


def test_expired_link(client, verification_emails, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "email_verification_token_expire_minutes", -1)
    client.post(API + "register", json={"email": EMAIL, "password": "Rain-Cedar-87-Lighthouse"})
    r = client.get(API + "verify-email", params={"token": verification_emails[0]["token"]},
                   headers=HTML, follow_redirects=False)
    assert r.headers["location"] == "/login?verification=expired"
