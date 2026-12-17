from types import SimpleNamespace
import pytest
from app.services import evidence, hh_service, feed_service, ranking
from app.db.models import Exposure
from test_search_preferences import register_and_login


def test_two_directions_and_modality():
    text = 'Требования:\nPython, SQL, Docker, Git\nБудет плюсом: Excel\nJava не требуется'
    info = evidence.evidence(['Питон','sql'], text, ['Java'])
    assert info['interest'] == 1
    assert info['coverage'] == 0.5
    assert info['value'] == pytest.approx(.7)
    assert info['missing'] == ['docker','git']
    assert info['optional'] == ['excel']
    assert evidence.evidence(['SQL'], 'MySQL', [])['value'] == 0
    assert evidence.evidence(['SQL'], '', [])['value'] is None
    assert ranking.combine({'skills':None}, [], 1) == (None, [])


def test_direction():
    pref = SimpleNamespace(position='ML',positions=['Аналитик'])
    assert evidence.direction('Бизнес-аналитик',pref) < evidence.direction('Аналитик данных',pref)
    assert evidence.direction('ML Engineer',pref) is None


def test_feedback_and_refinement(client, verification_emails, monkeypatch, test_database):
    token = register_and_login(client,'model@example.com',verification_emails)
    headers = {'Authorization': f'Bearer {token}'}
    pref = client.post('/api/v1/search-preferences',headers=headers,
                       json={'position':'QA','skills':['SQL','Python']}).json()
    job = dict(id='987',name='QA',alternate_url='https://hh.ru/vacancy/987',
               snippet={'requirement':'SQL'})
    monkeypatch.setattr(feed_service,'search_vacancies',lambda **kw:dict(items=[job]))
    monkeypatch.setattr(hh_service,'get_vacancy',lambda key:dict(description='<p>Требования: SQL, Python</p>'))
    base = '/api/v1/vacancies/'
    def feed():
        return client.get(base+'feed',headers=headers,params={'preference_id':pref['id']}).json()['items'][0]
    card = feed()
    with test_database() as db:
        assert db.query(Exposure).count() == 0
    updated = client.post(base+'refine',headers=headers,json={'ticket':card['ticket']}).json()
    assert updated['match_score'] == 100 > card['match_score']
    assert feed()['match_score'] == 100
    body = dict(ticket=updated['ticket'],position=1)
    for event in ('shown','shown','details','source_click'):
        assert client.post(base+'observe',headers=headers,json=dict(body,event=event)).status_code == 204
    assert client.post(base+'observe',headers=headers,json=dict(body,ticket='bad',event='shown')).status_code == 422
    assert client.get('/api/v1/admin/ranking',headers=headers).status_code == 403
    assert client.put(base+str(card['id'])+'/decision',headers=headers,json=dict(body,decision='saved')).status_code == 200
    with test_database() as db:
        row = db.query(Exposure).one()
        assert row.features['full'] and row.details and row.source_click and row.outcome=='saved'
