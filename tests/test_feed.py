from app.services import feed_service
from test_search_preferences import register_and_login


def test_feed_ranking_salary_and_decisions(client, verification_emails, monkeypatch):
    token = register_and_login(client, 'feed@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    response = client.post('/api/v1/search-preferences', headers=headers, json={
        'position': 'Python Developer', 'city_id': '1',
        'skills': ['Python'], 'metro_stations': [{'id': '8.1'}],
        'priority_order': ['metro', 'skills', 'salary'],
    })
    assert response.status_code == 201
    preference_id = response.json()['id']

    def fake_search(text, area, page, per_page, experience=None):
        assert area == 1
        assert text.startswith('NAME:("Python Developer" OR ') and '"Разработчик Python"' in text
        assert experience is None
        return {'pages': 1, 'items': [
            {'id': '101', 'name': 'Python Developer', 'alternate_url': 'https://hh.ru/vacancy/101',
             'salary': {'from': 120000, 'currency': 'RUR'},
             'snippet': {'requirement': 'Python'}},
            {'id': '102', 'name': 'Python Developer', 'alternate_url': 'https://hh.ru/vacancy/102',
             'salary': {'from': 120000, 'currency': 'RUR'},
             'address': {'metro_stations': [{'station_id': '8.1', 'station_name': 'Авиамоторная'}]}},
            {'id': '103', 'name': 'Python Developer', 'alternate_url': 'https://hh.ru/vacancy/103',
             'salary': {'to': 40000, 'currency': 'RUR'}},
        ]}

    monkeypatch.setattr(feed_service, 'search_vacancies', fake_search)
    params = {'preference_id': preference_id, 'salary_min': 100000}
    response = client.get('/api/v1/vacancies/feed', headers=headers, params=params)
    assert response.status_code == 200
    cards = response.json()['items']
    assert [card['external_id'] for card in cards] == ['102', '101']
    assert cards[0]['match_score'] > cards[1]['match_score']

    response = client.put(f"/api/v1/vacancies/{cards[0]['id']}/decision", headers=headers, json={'decision': 'saved'})
    assert response.status_code == 200
    assert response.json()['status'] == 'saved'
    response = client.get('/api/v1/vacancies/feed', headers=headers, params=params)
    assert [card['external_id'] for card in response.json()['items']] == ['101']

    response = client.put(f"/api/v1/vacancies/{cards[1]['id']}/decision", headers=headers, json={'decision': 'skipped'})
    assert response.status_code == 200
    assert response.json()['status'] is None
    response = client.get('/api/v1/vacancies/feed', headers=headers, params=params)
    assert response.json()['items'] == []


def test_feed_requires_own_profile(client, verification_emails):
    token = register_and_login(client, 'feed-owner@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    response = client.post('/api/v1/search-preferences', headers=headers, json={'position': 'Python'})
    params = {'preference_id': response.json()['id']}
    assert client.get('/api/v1/vacancies/feed', params=params).status_code == 401
    other = register_and_login(client, 'feed-other@example.com', verification_emails)
    assert client.get('/api/v1/vacancies/feed', headers={'Authorization': f'Bearer {other}'}, params=params).status_code == 404
    assert client.get('/api/v1/vacancies/feed', headers=headers, params={**params, 'salary_min': 200, 'salary_max': 100}).status_code == 422



def test_feed_filters_title_and_experience(client, verification_emails, monkeypatch):
    token = register_and_login(client, 'strict-feed@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    response = client.post('/api/v1/search-preferences', headers=headers, json={
        'position': 'ML', 'positions': ['DS'], 'city_id': '1',
        'experience': 'noExperience', 'skills': ['Python'],
        'priority_order': ['experience', 'skills'],
    })
    assert response.status_code == 201
    preference_id = response.json()['id']

    def vacancy(id, name, experience):
        return {
            'id': id, 'name': name,
            'alternate_url': f'https://hh.ru/vacancy/{id}',
            'experience': {'id': experience},
            'snippet': {'requirement': 'Python'},
        }

    def fake_search(text, area, page, per_page, experience=None):
        assert area == 1
        assert experience == ('noExperience',)
        assert text == 'NAME:("ML" OR "Machine Learning" OR "Машинное обучение" OR "DS" OR "Data Scientist" OR "Data Science" OR "Специалист по данным")'
        return {'pages': 1, 'items': [
            vacancy('201', 'Junior Data Scientist', 'noExperience'),
            vacancy('202', 'Senior ML Engineer', 'moreThan6'),
            vacancy('203', 'Руководитель отдела мебели', 'noExperience'),
            vacancy('204', 'HTML-разработчик', 'noExperience'),
            vacancy('205', 'Стажёр Machine Learning', 'noExperience'),
            vacancy('206', 'ML Engineer', None),
            vacancy('207', 'ML Engineer', 'between1And3'),
        ]}

    monkeypatch.setattr(feed_service, 'search_vacancies', fake_search)
    response = client.get('/api/v1/vacancies/feed', headers=headers,
                          params={'preference_id': preference_id})
    assert response.status_code == 200
    cards = response.json()['items']
    assert [card['external_id'] for card in cards] == ['201', '205']
    assert cards[0]['match_score'] == 98
    assert 'experience' in cards[0]['matched_criteria']


def test_experience_priority_affects_match_score():
    from app.db.models import SearchPreference

    preference = SearchPreference(
        position='ML', experience='noExperience', skills=['Python', 'SQL'],
        metro_stations=[], schedules=[], employment_types=[],
        priority_order=['experience', 'skills'],
    )
    item = {'name': 'ML Engineer', 'experience': {'id': 'noExperience'},
            'snippet': {'requirement': 'Python'}}
    score, matched = feed_service.calculate_match(item, preference, None, None)
    assert score == 85
    assert 'experience' in matched


def test_hh_search_sends_experience(monkeypatch):
    import httpx
    from app.services import hh_service

    monkeypatch.setattr(hh_service, 'get_application_token', lambda: 'test-token')

    def fake_get(url, **kwargs):
        assert kwargs['params']['experience'] == 'noExperience'
        return httpx.Response(200, json={'items': []}, request=httpx.Request('GET', url))

    monkeypatch.setattr(hh_service.httpx, 'get', fake_get)
    assert hh_service.search_vacancies('ML', experience='noExperience') == {'items': []}
