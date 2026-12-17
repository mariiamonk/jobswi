import httpx
from app.services import providers


def test_trud_budget_and_public_fields(monkeypatch):
    monkeypatch.setattr(providers.settings, 'trudvsem_timeout', 22)
    monkeypatch.setattr(providers.settings, 'provider_timeout', 4)
    assert providers.timeout_for('superjob') == 4

    def fake(url, **kw):
        assert kw['timeout'] == 22
        assert 'X-Api-App-Id' not in kw['headers']
        vacancy = {'id': '001', 'region': {'name': 'Город Москва'},
                   'vac_url': 'https://trudvsem.ru/vacancy/card/123/001',
                   'job-name': 'Продавец', 'qualification': '-',
                   'requirements': 'Работа с кассой', 'requirement': {'experience': 0}}
        return httpx.Response(200, request=httpx.Request('GET', url),
                              json={'results': {'vacancies': [{'vacancy': vacancy}]}})
    monkeypatch.setattr(httpx, 'get', fake)
    row = providers.download('trudvsem', 'продавец', 'Москва', 0, 5)['items'][0]
    assert row['description'] == 'Работа с кассой'
    assert row['experience']['id'] == 'noExperience'
