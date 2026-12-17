"""One diagnostic request per enabled source. No private data or response bodies."""
import socket
import ssl
import sys
import time
import httpx

from app.core.config import settings
from app.services import hh_service, providers


def reason(exc):
    if isinstance(exc, hh_service.RateLimit):
        return f'HTTP 429, повтор через {exc.retry_after} с'
    if isinstance(exc, hh_service.HHServiceError):
        exc = exc.__cause__
    if isinstance(exc, httpx.HTTPStatusError):
        r = exc.response
        label = f'HTTP {r.status_code}'
        try:
            errors = r.json().get('errors', [])
        except (ValueError, AttributeError):
            return label
        if isinstance(errors, list):
            for e in errors:
                if isinstance(e, dict) and e.get('value') in (
                    'token_expired', 'bad_authorization', 'user_auth_expected',
                    'invalid_client', 'application_not_found', 'captcha_required',
                ):
                    return label + ' · ' + e['value']
        return label
    if isinstance(exc, httpx.ConnectTimeout):
        return 'тайм-аут подключения (ConnectTimeout)'
    if isinstance(exc, httpx.ReadTimeout):
        return 'сервер не ответил вовремя (ReadTimeout)'
    if isinstance(exc, httpx.ProxyError):
        return 'ошибка прокси'
    if isinstance(exc, httpx.RequestError):
        kind = type(exc).__name__
        for _ in range(8):
            if isinstance(exc, socket.gaierror):
                return 'не удалось определить адрес сервера (DNS)'
            if isinstance(exc, ssl.SSLError):
                return 'ошибка TLS или сертификата'
            if not exc:
                break
            exc = exc.__cause__ or exc.__context__
        return kind
    return 'неожиданный формат ответа или отсутствуют обязательные поля'


def probe(name):
    if name == 'hh':
        if not settings.hh_client_id.strip() or not settings.hh_client_secret.strip():
            print('hh · не заполнены HH_CLIENT_ID или HH_CLIENT_SECRET')
            return False
        stage = 'получение токена'
    else:
        stage = 'поиск'
    start = time.monotonic()
    try:
        if name == 'hh':
            hh_service.get_application_token()
            print('hh · токен получен')
            stage = 'поиск'
            result = hh_service.search_vacancies(text='продавец', area=1, page=0, per_page=5)
        elif name in ('habr', 'geekjob'):
            result = providers.download(name, 'Python' if name == 'habr' else '', '', 0, 5)
        else:
            result = providers.download(name, 'продавец', 'Москва', 0, 5)
    except (hh_service.HHServiceError, httpx.HTTPError, ValueError, TypeError,
            KeyError, AttributeError, IndexError, OverflowError) as exc:
        print(f'{name} · {stage} · {reason(exc)} · {time.monotonic()-start:.1f} с')
        return False
    count = len(result['items'])
    print(f'{name} · карточек {count} · {time.monotonic()-start:.1f} с',
          'исключено', result.get('excluded', {}))
    if not count:
        print('Нет подходящих записей в тестовой выборке. Соединение установлено.')
    return count > 0


def main():
    ok = True
    for name, enabled in providers.active().items():
        if not enabled:
            print(name, 'отключён')
        elif not probe(name):
            ok = False
    return int(not ok)


if __name__ == '__main__':
    sys.exit(main())
