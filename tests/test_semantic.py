from types import SimpleNamespace
import pytest
from app.services import semantic, feed_service, hh_service
from test_search_preferences import register_and_login


class Encoder:
    """Controlled cosine values, not a quality evaluation of pretrained weights."""
    def encode(self, texts, **kwargs):
        return [(0.,1.) if 'чужая' in t else (1.,0.) for t in texts]


@pytest.mark.parametrize('title,focus,good,bad', [
    ('Аналитик','Продуктовые метрики SQL','Считать метрики продукта и готовить отчеты SQL для отдела по работе с клиентами',
     'Классификация ветеринарных препаратов и кормов. Необходимо профильное образование ветеринарного врача и опыт в аптеке.'),
    ('Продавец','Магазин одежды касса','Консультации клиентов в магазине одежды и работа на кассе весь рабочий день в смену',
     'Корпоративные продажи промышленного оборудования для заводов выезд на объекты и холодные звонки'),
    ('Флорист','Букеты роз','Составлять букеты на свадьбы и принимать заказы от клиентов по телефону каждый день',
     'Преподавать в школе проводить лекции для взрослых проводить мастер классы по основам профессии')
])
def test_open_vocabulary(title,focus,good,bad,monkeypatch):
    p=SimpleNamespace(position=title,positions=[],focus=focus,skills=[])
    docs={1:(title,good,True),2:(title,'чужая '+bad,True)}
    base=semantic.compare(p,docs)
    assert base[1]['relevance'] > base[2]['relevance'] and not base[2]['reject']
    monkeypatch.setattr(semantic,'model',lambda: Encoder())
    results=semantic.compare(p,docs)
    assert results[1]['relevance']>results[2]['relevance']
    assert results[2]['reject'] and not results[1]['reject']
    p.focus=''
    assert not semantic.compare(p,docs)[2]['reject']


def test_failure(monkeypatch):
    monkeypatch.setattr(semantic,'model',lambda: object())
    assert semantic.vectors(['hello']) is None


def test_search_and_refine(client,verification_emails,monkeypatch):
    monkeypatch.setattr(semantic,'model',lambda: Encoder())
    token=register_and_login(client,'semantic@example.com',verification_emails)
    headers={'Authorization': 'Bearer '+token}
    pref=client.post('/api/v1/search-preferences',headers=headers,json={
        'position':'Аналитик','skills':['SQL','Python'],'focus':'Работа с метриками'}).json()
    assert pref['focus']=='Работа с метриками'
    def search(**kwargs):
        assert 'метриками' not in kwargs['text']
        return dict(items=[dict(id=str(n),name=name,alternate_url=f'https://hh.ru/vacancy/{n}',
                        snippet={'requirement':text}) for n,(name,text) in enumerate([
            ('Аналитик','чужая область где важен только опыт работы ветеринарным врачом в ветеринарной аптеке'),
            ('Специалист по отчётности','SQL Python'), ('Аналитик','Данные')],1)])
    monkeypatch.setattr(feed_service,'search_vacancies',search)
    base='/api/v1/vacancies/'
    result=client.get(base+'feed',headers=headers,params={'preference_id':pref['id']}).json()
    assert result['diagnostics']['search_mode']=='minilm'
    assert result['check_first']
    assert result['diagnostics']['excluded']['context']==1
    assert {row['external_id'] for row in result['items']}=={'2','3'}
    monkeypatch.setattr(hh_service,'get_vacancy',lambda key:dict(description='чужая область где нужен опыт ветеринарного врача'))
    update=client.post(base+'refine',headers=headers,json={'ticket':result['items'][1]['ticket']})
    assert update.json()=={'irrelevant':True}
