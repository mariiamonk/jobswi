import httpx
import pytest
from app.services import providers as p, feed_service as feed, hh_service
from app.db.models import User,Vacancy,FeedRun
from test_search_preferences import register_and_login

TR={'vacancy':{'id':'42','job-name':'QA','vac_url':'http://trudvsem.ru/vacancy/card/1/42',
               'company':{'name':'Работа'},'region':{'name':'г. Москва'},
               'duty':'<p>SQL</p>', 'requirement':{'experience':0,'qualification':'Python'},
               'salary_min':100000,'addresses':{'address':[{'location':'Москва, ул. Садовая','lat':55.6,'lng':37.4}]}}}
SJ={'id':42,'profession':'QA','link':'https://www.superjob.ru/vakansii/qa-42.html',
    'town':{'title':'Москва'},'payment_from':90000,'payment_to':92000,'currency':'rub','work':'Manual QA',
    'experience':{'title':'Без опыта'},'firm_name':'SJ'}
BASE='/api/v1/vacancies/'
ADM='/api/v1/admin/'


@pytest.fixture
def sites(monkeypatch):
    monkeypatch.setattr(p.settings,'trudvsem_enabled',True)
    monkeypatch.setattr(p.settings,'superjob_key','test-only')
    monkeypatch.setattr(p,'_pause',{})
    monkeypatch.setattr(p,'_cache',p.OrderedDict())
    monkeypatch.setattr(feed,'search_vacancies',lambda **kw:{'pages':1,'items':[
        dict(id='42',name='QA',alternate_url='https://hh.ru/vacancy/42')]})
    calls=[]
    def get(url,params,headers,**kwargs):
        calls.append((url,params,headers))
        if 'superjob' in url:
            data={'objects':[SJ],'more':False}
        else:
            data={'status':'200','meta':{'total':1},'results':{'vacancies':[TR]}}
        return httpx.Response(200,json=data,request=httpx.Request('GET',url))
    monkeypatch.setattr(httpx,'get',get)
    return calls


@pytest.fixture
def account(client,verification_emails):
    token=register_and_login(client,'multi@example.com',verification_emails)
    headers={'Authorization':'Bearer '+token}
    pref=client.post('/api/v1/search-preferences',headers=headers,json={
        'position':'QA','city_name':'Москва','city_id':'1','focus':'SQL Python'})
    return headers,{'preference_id':pref.json()['id'],'pages_per_batch':3}


def test_sources_and_details(client,account,sites,monkeypatch,test_database):
    h,args=account
    assert len(client.get(BASE+'sources',headers=h).json())==3
    def load(**kw):
        return client.get(BASE+'feed',headers=h,params={**args,**kw}).json()['items']
    cards=load()
    assert {c['source'] for c in cards}=={'hh', 'superjob', 'trudvsem'}
    assert len({c['id'] for c in cards})==3
    assert all(c['external_id']=='42' for c in cards)
    assert len(load())==3 and len(sites)==2
    for url,params,headers in sites:
        assert ('X-Api-App-Id' in headers)==('superjob' in url)
        assert 'Python' not in str(params)
    assert [c['source'] for c in load(salary_min=95000,source='trudvsem')]==['trudvsem']
    assert load(salary_min=95000,source='superjob')==[]
    monkeypatch.setattr(hh_service,'get_vacancy',lambda *a:pytest.fail('wrong provider'))
    job=load(source='trudvsem')[0]
    key=str(job['id'])
    assert 'SQL' in client.get(BASE+key+'/details',headers=h).json()['description']
    assert client.put(BASE+key+'/decision',headers=h,json={'decision':'saved'}).is_success
    assert client.get(BASE+'favorites',headers=h).json()['items'][0]['source']=='trudvsem'
    assert len(load())==2
    with test_database() as db:
        db.get(Vacancy,int(key)).is_hidden=True
        db.commit()
    assert client.get(BASE+key+'/details',headers=h).status_code==404
    assert len(load())==2


def test_outage(client,account,sites,monkeypatch,test_database):
    h,args=account
    def fail(**kw):
        raise hh_service.RateLimit(60)
    monkeypatch.setattr(feed,'search_vacancies',fail)
    result=client.get(BASE+'feed',headers=h,params=args).json()
    assert len(result['items'])==2 and result['warning']
    assert client.get(BASE+'feed',headers=h,params=dict(args,source='hh')).status_code==429
    with test_database() as db:
        assert db.query(FeedRun).filter_by(error='rate_limit').count()==2


def test_admin(client,account,sites,test_database):
    h,args=account
    card=client.get(BASE+'feed',headers=h,params=dict(args,source='superjob')).json()['items'][0]
    ticket=card['ticket']
    for action in ['shown','shown','details','source_click']:
        assert client.post(BASE+'observe',headers=h,json=dict(event=action,position=1,ticket=ticket)).status_code==204
    assert client.put(BASE+str(card['id'])+'/decision',headers=h,json=dict(decision='skipped',ticket=ticket)).is_success
    assert client.get(ADM+'analytics',headers=h).status_code==403
    for role in ['admin','superadmin']:
        with test_database() as db:
            db.query(User).first().role=role
            db.commit()
        data=client.get(ADM+'analytics',headers=h).json()
        row=next(s for s in data['sources'] if s['source']=='superjob')
        assert row['shown']==row['details']==row['clicks']==row['skipped']==row['runs']==1
        assert client.get(ADM+'vacancies?source=hh',headers=h).json()['total']==0
        export=client.post(ADM+'training-export',headers=h)
        if role=='admin':
            assert export.status_code==403
        else:
            assert export.json()['rows'][0]['outcome']=='skipped'
            assert all(k not in export.text for k in ['user_id','@','SQL','Python',ticket])
            assert client.get(ADM+'audit-logs',headers=h).json()['items'][0]['action']=='training_export'


def test_validation(sites,monkeypatch):
    assert p.adapt('superjob',dict(SJ,town={'title':'Казань'}),'Москва') is None
    with pytest.raises(ValueError):
        p.adapt('superjob',dict(SJ,link='https://superjob.ru.example.org/1'),'Москва')
    assert p.adapt('trudvsem',TR,'Москва')['experience']['id']=='noExperience'
    assert p.adapt('superjob',SJ,'Москва')['salary']['currency']=='RUR'
    assert p.adapt('trudvsem',TR,'Москва')['address']['lng']==37.4
    def response(data,code=200):
        monkeypatch.setattr(httpx,'get',lambda url,**kw:httpx.Response(code,json=data,request=httpx.Request('GET',url)))
    response({'status':'200','meta':{'total':0},'results':{}})
    assert p.read('trudvsem','QA','',0,10)['items']==[]
    response({'status':'500','results':{}})
    assert p.read('trudvsem','QA','',1,10)['error']=='schema'
    response({},429)
    assert p.read('trudvsem','QA','',2,10)['error']=='rate_limit'
    response({'objects':[]})
    assert p.read('trudvsem','QA','',2,10)['error']=='rate_limit'
    assert p.read('superjob','QA','',2,10)['items']==[]


def test_verify_sources(client,account,sites,test_database,monkeypatch):
    h,args=account
    cards = client.get(BASE+'feed',headers=h,params=args).json()['items']
    with test_database() as db:
        db.query(User).first().role='admin'
        db.commit()
    for c in cards:
        if c['source']=='hh':
            continue
        endpoint=ADM+'vacancies/'+str(c['id'])+'/check'
        r=client.post(endpoint,headers=h)
        assert r.status_code==200 and r.json()['source']==c['source']
    assert client.get(ADM+'audit-logs?q=vacancy_checked',headers=h).json()['total']==2
    assert client.get(ADM+'audit-logs?q=missing',headers=h).json()['total']==0
    monkeypatch.setattr(httpx,'get',lambda url,**kw:httpx.Response(200,json={'objects':[]},request=httpx.Request('GET',url)))
    assert client.post(endpoint,headers=h).status_code==502
    with test_database() as db:
        assert db.query(Vacancy).filter_by(is_open=True).count()==3


def test_pagination_and_timeout(sites,monkeypatch):
    p.read('superjob','QA','Москва',1,20)
    assert sites[0][1]['page']==1
    def timeout(*args,**kw):
        raise httpx.ReadTimeout('private details')
    monkeypatch.setattr(httpx,'get',timeout)
    assert p.read('trudvsem','QA','Москва',0,20)=={'error':'timeout'}


def test_cross_duplicate_and_city(client,account,sites,monkeypatch):
    h,args=account
    monkeypatch.setattr(feed,'search_vacancies',lambda **kw:{'pages':1,'items':[
        dict(id='42',name='QA',alternate_url='https://hh.ru/vacancy/42',
             employer={'name':'Работа'},area={'name':'Москва'},address={'raw':'Москва, ул. Садовая'})]})
    data=client.get(BASE+'feed',headers=h,params=args).json()
    assert data['diagnostics']['excluded']['cross_duplicate']==1
    assert len(data['items'])==2


def test_revoke_after_unblock(client,account,verification_emails,test_database):
    h,_=account
    token=register_and_login(client,'operator@example.com',verification_emails)
    with test_database() as db:
        target=db.query(User).filter_by(email='multi@example.com').one().id
        db.query(User).filter_by(email='operator@example.com').one().role='admin'
        db.commit()
    for active in (False,True):
        assert client.patch(ADM+f'users/{target}/status',headers={'Authorization':'Bearer '+token},
                            json={'is_active':active}).is_success
    assert client.get('/api/v1/auth/me',headers=h).status_code==401
