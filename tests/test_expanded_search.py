from types import SimpleNamespace

import httpx
import pytest

from app.services import feed_service, hh_service, search_cache
from app.services.job_titles import get_title_terms, title_matches
from test_search_preferences import register_and_login


@pytest.mark.parametrize('title,match,other', [
    ('QA', 'Тестировщик ПО', 'Qatar'),
    ('аналитик-данных', 'Junior Data Analyst', 'Бизнес-аналитик'),
    ('ML', 'Machine Learning Engineer', 'HTML'),
    ('C++', 'Senior C++ Developer', 'C# Developer'),
    ('DS', 'Data Scientist', 'Ads'),
    ('ПРОГРАММИСТ Python', 'Python-разработчик', 'Java Developer'),
])
def test_aliases(title, match, other):
    terms = get_title_terms(SimpleNamespace(position=title, positions=[]))
    assert title_matches(match, terms)
    assert not title_matches(other, terms)


def test_cache(monkeypatch):
    calls = []
    clock = [1]
    monkeypatch.setattr(search_cache, 'monotonic', lambda: clock[0])

    def search(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise hh_service.HHServiceError('offline')
        return {'items': [1]}

    monkeypatch.setattr(hh_service, 'search_vacancies', search)
    monkeypatch.setattr(search_cache, '_cache', search_cache.OrderedDict())
    with pytest.raises(hh_service.HHServiceError):
        search_cache.search_vacancies(text='qa')
    search_cache.search_vacancies(text='qa')['items'].clear()
    assert search_cache.search_vacancies(text='qa')['items'] == [1]
    search_cache.search_vacancies(text='qa', area=1)
    clock[0] += 121
    search_cache.search_vacancies(text='qa')
    assert len(calls) == 4


def test_cooldown_and_retry(monkeypatch):
    codes = iter([503, 200, 429])
    monkeypatch.setattr(hh_service, '_resume_at', 0)
    monkeypatch.setattr(hh_service, 'get_application_token', lambda: 'mock')
    monkeypatch.setattr(httpx, 'get', lambda url, **kw: httpx.Response(
        next(codes), request=httpx.Request('GET', url),
        headers={'Retry-After': '20'}, json={'items': []}))
    assert hh_service.search_vacancies('qa')['items'] == []
    for _ in range(2):
        with pytest.raises(hh_service.RateLimit) as error:
            hh_service.search_vacancies('qa')
        assert error.value.retry_after == 20


def test_pages_and_review(client, verification_emails, monkeypatch):
    token = register_and_login(client, 'review@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    profile = client.post('/api/v1/search-preferences', headers=headers,
                          json={'position': 'QA', 'city_id': '1'}).json()
    params = {'preference_id': profile['id'], 'pages_per_batch': 3}
    row = dict(id='123', name='Тестировщик', alternate_url='https://hh.ru/vacancy/123')

    def fake(page, **kwargs):
        if page == 2:
            raise hh_service.RateLimit(30)
        return {'pages': 4, 'items': [row] if page else [row, {}, dict(row, name='Врач')]}

    monkeypatch.setattr(feed_service, 'search_vacancies', fake)
    base = '/api/v1/vacancies/'
    result = client.get(base+'feed', headers=headers, params=params).json()
    assert result['diagnostics']['excluded'] == {'duplicate': 1, 'title': 1, 'missing_fields': 1}
    assert result['next_page'] == 2 and result['has_more'] and result['warning']
    retry = client.get(base+'feed', headers=headers, params={**params, 'page': 2})
    assert retry.status_code == 429 and retry.headers['Retry-After'] == '30'
    key = result['items'][0]['id']
    url = base+'favorites?decision=skipped'
    for decision, count in [('skipped', 1), ('saved', 0)]:
        response = client.put(f'{base}{key}/decision', headers=headers, json={'decision': decision})
        assert response.status_code == 200
        assert len(client.get(url, headers=headers).json()['items']) == count
        assert not client.get(base+'feed', headers=headers, params=params).json()['items']
    assert client.get(base+'favorites', headers=headers).json()['items'][0]['id'] == key
