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

def test_get_metro_stations(client, monkeypatch):
    def fake_get(url, **kwargs):
        assert url == f"{hh_service.HH_API_URL}/metro/1"

        return httpx.Response(
            200,
            json={
                "id": "1",
                "name": "Москва",
                "lines": [
                    {
                        "id": "2",
                        "name": "Замоскворецкая",
                        "hex_color": "26934C",
                        "stations": [
                            {
                                "id": "test-1",
                                "name": "Динамо",
                            },
                            {
                                "id": "test-2",
                                "name": "Белорусская",
                            },
                        ],
                    },
                ],
            },
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(hh_service.httpx, "get", fake_get)

    response = client.get("/api/v1/areas/metro/1")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["name"] == "Белорусская"
    assert data[1]["name"] == "Динамо"
    assert data[0]["id"] == "test-2"
    assert data[0]["line_name"] == "Замоскворецкая"
    assert data[0]["color"] == "26934C"


def test_get_metro_returns_empty_list(client, monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(
            404,
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(hh_service.httpx, "get", fake_get)

    response = client.get("/api/v1/areas/metro/999999")

    assert response.status_code == 200
    assert response.json() == []


def test_get_metro_handles_hh_error(client, monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(
            503,
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(hh_service.httpx, "get", fake_get)

    response = client.get("/api/v1/areas/metro/1")

    assert response.status_code == 502