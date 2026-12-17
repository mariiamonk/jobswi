import pytest
from app.services import geo, hh_service, feed_service
from test_search_preferences import register_and_login

STATIONS = [
    dict(id='a', name='A', lat=55.01, lng=37),
    dict(id='b', name='B', lat=55.005, lng=37),
    dict(id='c', name='C', lat=55.001, lng=37),
]


def test_distance():
    assert geo.haversine((0, 0), (0, 1)) == pytest.approx(111195, abs=1)
    assert geo.haversine((55, 37), (55, 37)) == 0
    for invalid in [None, {}, {'lat':91, 'lng':37}, {'lat':'NaN','lng':0}]:
        assert geo.point(invalid) is None


def test_radius():
    address = dict(lat=55, lng=37)
    result = geo.locate(address, STATIONS, {'a','b'}, 750)
    assert [s['id'] for s in result['nearby']] == ['c','b']
    assert [s['id'] for s in result['selected']] == ['b','a']
    assert 0 < result['factor'] < 1
    assert geo.locate(address, STATIONS, {'a'}, 750)['factor'] == 0
    assert geo.locate(address, [], {'a'}, 750)['factor'] is None


def test_geo_feed_and_details(client, verification_emails, monkeypatch):
    token = register_and_login(client, 'geo@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    profile = client.post('/api/v1/search-preferences', headers=headers, json={
        'position':'QA','city_id':'1','metro_stations':[{'id':'a'},{'id':'b'}]}).json()
    monkeypatch.setattr(geo, '_catalog', geo.OrderedDict())
    monkeypatch.setattr(hh_service, 'get_metro_stations', lambda city: STATIONS)
    rows = [dict(id=str(n), name='QA', alternate_url=f'https://hh.ru/vacancy/{n}',
                 address=dict(lat=y, lng=37), snippet={'responsibility':'Фрагмент...'})
            for n,y in enumerate([55.03,55], 1)]
    monkeypatch.setattr(feed_service, 'search_vacancies', lambda **kw: dict(items=rows))
    url = '/api/v1/vacancies/'
    params = dict(preference_id=profile['id'], radius_m=750)
    cards = client.get(url+'feed', headers=headers, params=params).json()['items']
    assert cards[0]['external_id'] == '2'
    assert cards[0]['match_score'] > cards[1]['match_score']
    assert 'location' not in cards[0] and 'coordinates' not in cards[0]
    assert client.get(url+'feed', headers=headers, params={**params,'radius_m':0}).status_code == 422
    details = url+str(cards[0]['id'])+'/details'
    monkeypatch.setattr(hh_service, 'get_vacancy', lambda key: {'description':'<p>А</p>'*500+'<li>Конец</li>'})
    text = client.get(details, headers=headers).json()['description']
    assert text.count('А') == 500 and text.endswith('• Конец')
    monkeypatch.setattr(hh_service, 'get_vacancy', lambda key: None)
    assert client.get(details, headers=headers).json()['description'] == text
    from app.services import recommend
    monkeypatch.setattr(recommend, "TTL", 0)
    assert client.get(details, headers=headers).status_code == 404
