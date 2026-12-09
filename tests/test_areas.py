import httpx

from app.services import hh_service


def test_search_cities(client, monkeypatch):
    def fake_get(url, **kwargs):
        assert url == f"{hh_service.HH_API_URL}/suggests/area_leaves"
        assert kwargs["params"]["text"] == "Мос"

        return httpx.Response(
            200,
            json={
                "items": [
                    {"id": "1", "text": "Москва"},
                ],
            },
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(
        hh_service.httpx,
        "get",
        fake_get,
    )

    response = client.get(
        "/api/v1/areas/cities",
        params={"text": "Мос"},
    )

    assert response.status_code == 200
    assert response.json() == [
        {"id": "1", "name": "Москва"},
    ]


def test_search_cities_rejects_short_text(client):
    response = client.get(
        "/api/v1/areas/cities",
        params={"text": "М"},
    )

    assert response.status_code == 422


def test_search_cities_handles_hh_error(client, monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(
            503,
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(
        hh_service.httpx,
        "get",
        fake_get,
    )

    response = client.get(
        "/api/v1/areas/cities",
        params={"text": "Москва"},
    )

    assert response.status_code == 502