import threading
import httpx
from app.core.config import settings


HH_API_URL = "https://api.hh.ru"

_application_token: str | None = None
_token_lock = threading.Lock()


class HHServiceError(Exception):
    """Ошибка при обращении к API HeadHunter"""


def get_application_token() -> str:
    """Получает токен приложения и сохраняет его в памяти"""

    global _application_token

    with _token_lock:
        if _application_token is not None:
            return _application_token

        try:
            response = httpx.post(
                f"{HH_API_URL}/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": settings.hh_client_id,
                    "client_secret": settings.hh_client_secret,
                },
                headers={
                    "HH-User-Agent": settings.hh_user_agent,
                },
                timeout=30.0,
            )
            response.raise_for_status()

        except httpx.HTTPStatusError as error:
            raise HHServiceError(
                "HeadHunter не выдал токен приложения: "
                f"HTTP {error.response.status_code}"
            ) from error

        except httpx.RequestError as error:
            raise HHServiceError(
                "Не удалось подключиться к HeadHunter для получения токена"
            ) from error

        token = response.json().get("access_token")

        if not token:
            raise HHServiceError(
                "HeadHunter не вернул access_token"
            )

        _application_token = token
        return _application_token


def search_vacancies(
    text: str,
    area: int | None = None,
    page: int = 0,
    per_page: int = 10,
) -> dict:
    """Ищет вакансии через API HeadHunter"""

    params = {
        "text": text,
        "page": page,
        "per_page": per_page,
    }

    if area is not None:
        params["area"] = area

    token = get_application_token()

    try:
        response = httpx.get(
            f"{HH_API_URL}/vacancies",
            params=params,
            headers={
                "HH-User-Agent": settings.hh_user_agent,
                "Authorization": f"Bearer {token}",
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as error:
        raise HHServiceError(
            "HeadHunter вернул ошибку при поиске вакансий: "
            f"HTTP {error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise HHServiceError(
            "Не удалось подключиться к HeadHunter API"
        ) from error


def search_cities(text: str) -> list[dict]:
    """Возвращает подсказки по названию города."""

    try:
        response = httpx.get(
            f"{HH_API_URL}/suggests/area_leaves",
            params={"text": text},
            headers={
                "HH-User-Agent": settings.hh_user_agent,
            },
            timeout=10.0,
        )
        response.raise_for_status()

        items = response.json().get("items", [])

        cities = []

        for item in items:
            cities.append({
                "id": item["id"],
                "name": item["text"],
            })

        return cities

    except httpx.HTTPStatusError as error:
        raise HHServiceError(
            "HeadHunter вернул ошибку при поиске городов: "
            f"HTTP {error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise HHServiceError(
            "Не удалось получить список городов"
        ) from error
        