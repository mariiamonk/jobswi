import threading
import time
import math
from email.utils import parsedate_to_datetime
import httpx
from app.core.config import settings


HH_API_URL = "https://api.hh.ru"

_application_token: str | None = None
_token_lock = threading.Lock()


_resume_at = 0.0
_token_backoff = 0.0


class HHServiceError(Exception):
    retry_after = None


class RateLimit(HHServiceError):
    def __init__(self, seconds):
        self.retry_after = seconds
        super().__init__(f"Лимит запросов исчерпан. Повтори через {seconds} с.")


def retry_delay(value):
    try:
        return max(1, int(value))
    except (ValueError, TypeError):
        try:
            return max(1, math.ceil(parsedate_to_datetime(value).timestamp() - time.time()))
        except (ValueError, TypeError, OverflowError, AttributeError):
            return 60


def check_limit(response):
    global _resume_at
    if response.status_code == 429:
        delay = retry_delay(response.headers.get("Retry-After"))
        _resume_at = max(_resume_at, time.monotonic() + delay)
        raise RateLimit(delay)





def get_application_token() -> str:
    """Получает токен приложения и сохраняет его в памяти"""

    global _application_token, _token_backoff

    with _token_lock:
        if _application_token is not None:
            return _application_token

        if time.monotonic() < _token_backoff:
            raise HHServiceError("HeadHunter: временная пауза после HTTP 403")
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
                timeout=8.0,
            )
            check_limit(response)
            response.raise_for_status()

        except httpx.HTTPStatusError as error:
            if error.response.status_code == 403:
                _token_backoff = time.monotonic() + 60
            raise HHServiceError(
                "HeadHunter не выдал токен приложения: "
                f"HTTP {error.response.status_code}"
            ) from error

        except httpx.RequestError as error:
            raise HHServiceError(
                "Не удалось подключиться к HeadHunter для получения токена"
            ) from error

        try:
            token = response.json().get("access_token")
        except (ValueError, AttributeError) as exc:
            raise HHServiceError("Некорректный ответ сервиса авторизации") from exc

        if not token:
            raise HHServiceError(
                "HeadHunter не вернул access_token"
            )

        _application_token = token
        return _application_token


def auth_failure(response):
    """Only invalidate a token rejected by the provider, never retry ordinary 403s."""
    if response.status_code == 401:
        return True
    if response.status_code != 403:
        return False
    try:
        errors = response.json().get("errors")
    except (ValueError, AttributeError):
        return False
    return isinstance(errors, list) and any(
        isinstance(e, dict) and e.get("type") == "oauth"
        and e.get("value") in ("bad_authorization", "token_expired") for e in errors
    )


def search_vacancies(
    text: str,
    area: int | None = None,
    page: int = 0,
    per_page: int = 10,
    experience: str | tuple[str, ...] | None = None,
) -> dict:
    """Ищет вакансии через API HeadHunter"""

    params = {
        "text": text,
        "page": page,
        "per_page": per_page,
    }

    if area is not None:
        params["area"] = area
    if experience:
        params["experience"] = experience

    global _application_token
    for attempt in range(2):
        remaining = math.ceil(_resume_at - time.monotonic())
        if remaining > 0:
            raise RateLimit(remaining)
        token = get_application_token()
        try:
            response = httpx.get(
                f"{HH_API_URL}/vacancies", params=params,
                headers={"HH-User-Agent": settings.hh_user_agent, "Authorization": f"Bearer {token}"},
                timeout=8.0,
            )
            check_limit(response)
            response.raise_for_status()
            data = response.json()
            if (not isinstance(data, dict) or not isinstance(data.get("items"), list)
                    or not isinstance(data.get("pages", 0), int)):
                raise ValueError
            return data
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            invalid_token = auth_failure(exc.response)
            if invalid_token:
                with _token_lock:
                    if token == _application_token:
                        _application_token = None
            if attempt or (not invalid_token and code < 500):
                raise HHServiceError(f"Ошибка поиска HeadHunter: HTTP {code}") from exc
        except httpx.RequestError as exc:
            if attempt:
                raise HHServiceError("Не удалось подключиться к HeadHunter API") from exc
        except ValueError as exc:
            raise HHServiceError("Некорректный ответ поиска HeadHunter") from exc
        time.sleep(0.25)


def get_vacancy(vacancy_id: str) -> dict | None:
    """Получает актуальное состояние вакансии из HeadHunter.

    Если HeadHunter вернул 404, вакансия считается закрытой или удалённой.
    """

    remaining = math.ceil(_resume_at - time.monotonic())
    if remaining > 0:
        raise RateLimit(remaining)
    token = get_application_token()

    try:
        response = httpx.get(
            f"{HH_API_URL}/vacancies/{vacancy_id}",
            headers={
                "HH-User-Agent": settings.hh_user_agent,
                "Authorization": f"Bearer {token}",
            },
            timeout=10.0,

        )
        check_limit(response)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError
        return data
    except ValueError as exc:
        raise HHServiceError("Не удалось прочитать описание вакансии") from exc

    except httpx.HTTPStatusError as error:
        raise HHServiceError(
            "HeadHunter вернул ошибку при проверке вакансии: "
            f"HTTP {error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise HHServiceError(
            "Не удалось подключиться к HeadHunter для проверки вакансии"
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


def get_metro_stations(city_id: str) -> list[dict]:
    """Возвращает станции метро выбранного города."""

    try:
        response = httpx.get(
            f"{HH_API_URL}/metro/{city_id}",
            headers={
                "HH-User-Agent": settings.hh_user_agent,
            },
            timeout=10.0,
        )

        if response.status_code == 404:
            return []

        response.raise_for_status()

        data = response.json()
        stations = []

        for line in data.get("lines", []):
            for station in line.get("stations", []):
                stations.append({
                    "id": station["id"],
                    "name": station["name"],
                    "line_id": line["id"],
                    "line_name": line["name"],
                    "color": line["hex_color"],
                    "lat": station.get("lat"), "lng": station.get("lng"),
                })

        return sorted(stations, key=lambda station: station["name"])

    except httpx.HTTPStatusError as error:
        raise HHServiceError(
            "HeadHunter вернул ошибку при получении метро: "
            f"HTTP {error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise HHServiceError(
            "Не удалось получить станции метро"
        ) from error