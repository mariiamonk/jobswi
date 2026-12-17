import httpx
from app.services import ranking, feed_service
from test_search_preferences import register_and_login


def test_aliases_and_boundaries():
    assert ranking.skills_score({'SQL','exel','ML'}, 'Excel, HTML, MySQL', []) == 1/3
    assert ranking.skills_score({'SQL','Python'}, 'Питон', ['SQL']) == 1
    assert ranking.levels('moreThan6') == ('between3And6','moreThan6')
    assert ranking.levels(None) is None
    assert httpx.QueryParams(experience=ranking.levels('between1And3')).get_list('experience') == list(ranking.LEVELS[:3])


def test_adjacent_feed(client, verification_emails, monkeypatch):
    token = register_and_login(client, 'near@example.com', verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    profile = client.post('/api/v1/search-preferences', headers=headers,
                          json={'position':'QA','experience':'between1And3'}).json()

    def fake(**kwargs):
        assert kwargs['experience'] == ranking.LEVELS[:3]
        return dict(items=[dict(id=str(n), name='QA', alternate_url=f'https://hh.ru/vacancy/{n}',
                                experience={'id':level}, address={'raw':'Адрес','metro_stations':[
                                    {'station_name':'Сокол','lat':55,'lng':37}]})
                           for n,level in enumerate(ranking.LEVELS,1)])
    monkeypatch.setattr(feed_service, 'search_vacancies', fake)
    result = client.get('/api/v1/vacancies/feed', headers=headers,
                        params={'preference_id':profile['id']}).json()
    cards = result['items']
    assert [c['external_id'] for c in cards] == ['2','1','3']
    assert [c['match_score'] for c in cards] == [100,74,36]
    assert 'experience' not in cards[1]['matched_criteria']
    assert cards[0]['address'] == 'Адрес'
    assert 'lat' not in cards[0]['metro_stations'][0]


def test_first_job_is_strict():
    assert ranking.levels('noExperience') == ('noExperience',)
    assert ranking.experience_score('noExperience','between1And3') == 0
    assert ranking.experience_score('between1And3','between3And6') == .25
    assert ranking.experience_score('between3And6','moreThan6') == .25
    assert ranking.experience_score('between3And6','between1And3') == .7
