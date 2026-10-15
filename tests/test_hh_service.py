from urllib.parse import parse_qs
import httpx
import pytest
from app.services import hh_service


@pytest.fixture(autouse=True)
def reset_application_token():
    """Сбрасывает кэш токена до и после каждого теста."""

    hh_service._application_token = None

    yield

    hh_service._application_token = None


def mock_http(monkeypatch, request, handler):
    """Подменяет HTTP-запросы к HeadHunter"""

    client = httpx.Client(
        transport=httpx.MockTransport(handler)
    )

    monkeypatch.setattr(hh_service.httpx, "post", client.post)
    monkeypatch.setattr(hh_service.httpx, "get", client.get)

    request.addfinalizer(client.close)

    return client


def test_get_application_token_success(monkeypatch, request):
    """Проверяет успешное получение токена"""

    def handler(http_request):
        assert http_request.url.path == "/token"
        assert http_request.headers["HH-User-Agent"]

        data = parse_qs(http_request.content.decode())

        assert data["grant_type"] == ["client_credentials"]
        assert data["client_id"] == [hh_service.settings.hh_client_id]
        assert data["client_secret"] == [
            hh_service.settings.hh_client_secret
        ]

        return httpx.Response(
            200,
            json={"access_token": "test-token"},
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    token = hh_service.get_application_token()

    assert token == "test-token"


def test_get_application_token_uses_cache(monkeypatch, request):
    """Проверяет, что повторный вызов использует кэш"""

    requests_count = 0

    def handler(http_request):
        nonlocal requests_count
        requests_count += 1

        return httpx.Response(
            200,
            json={"access_token": "test-token"},
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    first_token = hh_service.get_application_token()
    second_token = hh_service.get_application_token()

    assert first_token == "test-token"
    assert second_token == "test-token"
    assert requests_count == 1


def test_get_application_token_http_error(monkeypatch, request):
    """Проверяет обработку HTTP-ошибки при получении токена"""

    def handler(http_request):
        return httpx.Response(
            401,
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    with pytest.raises(
        hh_service.HHServiceError,
        match="HTTP 401",
    ):
        hh_service.get_application_token()


def test_get_application_token_network_error(monkeypatch, request):
    """Проверяет обработку сетевой ошибки при получении токена"""

    def handler(http_request):
        raise httpx.ConnectError(
            "Connection failed",
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    with pytest.raises(
        hh_service.HHServiceError,
        match="Не удалось подключиться",
    ):
        hh_service.get_application_token()


def test_get_application_token_missing_token(monkeypatch, request):
    """Проверяет ответ HH без access_token"""

    def handler(http_request):
        return httpx.Response(
            200,
            json={"error": "invalid_request"},
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    with pytest.raises(
        hh_service.HHServiceError,
        match="не вернул access_token",
    ):
        hh_service.get_application_token()


def test_search_vacancies_success(monkeypatch, request):
    """Проверяет поиск вакансий и параметры запроса"""

    def handler(http_request):
        assert http_request.url.path == "/vacancies"
        assert http_request.headers["Authorization"] == (
            "Bearer test-token"
        )
        assert http_request.headers["HH-User-Agent"]

        params = http_request.url.params

        assert params["text"] == "Python"
        assert params["area"] == "1"
        assert params["page"] == "2"
        assert params["per_page"] == "20"

        return httpx.Response(
            200,
            json={
                "items": [
                    {"id": "123", "name": "Python Developer"}
                ],
                "found": 1,
            },
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    monkeypatch.setattr(
        hh_service,
        "_application_token",
        "test-token",
    )

    result = hh_service.search_vacancies(
        text="Python",
        area=1,
        page=2,
        per_page=20,
    )

    assert result["found"] == 1
    assert result["items"][0]["id"] == "123"
    assert result["items"][0]["name"] == "Python Developer"


def test_search_vacancies_without_area(monkeypatch, request):
    """Проверяет поиск без указания региона"""

    def handler(http_request):
        params = http_request.url.params

        assert params["text"] == "Python"
        assert "area" not in params

        return httpx.Response(
            200,
            json={"items": [], "found": 0},
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    monkeypatch.setattr(
        hh_service,
        "_application_token",
        "test-token",
    )

    result = hh_service.search_vacancies(text="Python")

    assert result["items"] == []
    assert result["found"] == 0


def test_search_vacancies_http_error(monkeypatch, request):
    """Проверяет обработку HTTP-ошибки при поиске вакансий"""

    def handler(http_request):
        return httpx.Response(
            500,
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    monkeypatch.setattr(
        hh_service,
        "_application_token",
        "test-token",
    )

    with pytest.raises(
        hh_service.HHServiceError,
        match="HTTP 500",
    ):
        hh_service.search_vacancies(text="Python")


def test_search_vacancies_network_error(monkeypatch, request):
    """Проверяет обработку сетевой ошибки при поиске вакансий"""

    def handler(http_request):
        raise httpx.ConnectError(
            "Connection failed",
            request=http_request,
        )

    mock_http(monkeypatch, request, handler)

    monkeypatch.setattr(
        hh_service,
        "_application_token",
        "test-token",
    )

    with pytest.raises(
        hh_service.HHServiceError,
        match="Не удалось подключиться",
    ):
        hh_service.search_vacancies(text="Python")
