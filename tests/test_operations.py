from sqlalchemy import select
from app.db.models import User, Vacancy, SearchPreference
from app.services import providers
from test_admin import register_and_login, make_admin
from test_it_sources import public
from test_multisource import account, BASE

AUTH = '/api/v1/auth/'
ADMIN = '/api/v1/admin/'


def login(client, verification_emails, address):
    return {'Authorization': 'Bearer '+register_and_login(client, verification_emails, address)}


def test_lock(client, verification_emails, test_database):
    email = 'reader@example.com'
    h = login(client, verification_emails, email)
    admin = login(client, verification_emails, 'boss@example.com')
    make_admin(test_database, 'boss@example.com')
    for _ in range(5):
        assert client.post(AUTH+'login',json=dict(email=email,password='x')).status_code == 401
    valid = dict(email=email,password='example-password-123')
    assert client.post(AUTH+'login',json=valid).status_code == 429
    item, = client.get(ADMIN+'diagnostics',headers=admin).json()['blocked']
    path = ADMIN+'users/'+str(item['id'])+'/unlock'
    assert client.post(path,headers=h).status_code == 403
    assert client.post(path,headers=admin).status_code == 200
    assert client.post(AUTH+'login',json=valid).status_code == 200
    with test_database() as db:
        u=db.get(User,item['id'])
        u.login_until=1
        u.failed_logins=5
        db.commit()
    assert client.post(AUTH+'login',json=valid).status_code == 200


def test_revoke(client,verification_emails):
    h = login(client,verification_emails,'first@example.com')
    session, = client.get(AUTH+'sessions',headers=h).json()
    assert session['current']
    other = login(client,verification_emails,'second@example.com')
    path=AUTH+'sessions/'+session['id']
    assert client.delete(path,headers=other).status_code == 404
    assert client.delete(path,headers=h).status_code == 200
    assert client.get(AUTH+'me',headers=h).status_code == 401
    assert client.get(AUTH+'me',headers=other).status_code == 200


def test_admin_tools(client,verification_emails,test_database,monkeypatch):
    h=login(client,verification_emails,'boss@example.com')
    victim=login(client,verification_emails,'remove@example.com')
    make_admin(test_database,'boss@example.com')
    monkeypatch.setattr(providers,'active',lambda:{'geekjob':True})
    monkeypatch.setattr(providers.it_sources,'geekjob',lambda timeout,fresh: [{}] if fresh else [])
    assert client.get(ADMIN+'diagnostics',headers=victim).status_code==403
    assert client.post(ADMIN+'diagnostics/geekjob',headers=h).status_code==200
    assert client.get(ADMIN+'diagnostics',headers=h).json()['logs'][0]['source']=='geekjob'
    with test_database() as db:
        vid=db.scalar(select(User.id).where(User.email=='remove@example.com'))
        v=Vacancy(source='hh',external_id='123',name='QA',url='https://hh.ru/vacancy/123')
        db.add(v)
        db.commit()
        job=ADMIN+f'vacancies/{v.id}/purge'
    path=ADMIN+f'users/{vid}/purge'
    assert client.delete(path,headers=h).status_code==403
    with test_database() as db:
        db.scalar(select(User).where(User.email=='boss@example.com')).role='superadmin'
        db.commit()
    assert client.delete(job,headers=h).status_code==409
    with test_database() as db:
        db.scalar(select(Vacancy)).is_hidden=True
        db.commit()
    assert client.delete(job,headers=h).status_code==200
    assert client.delete(path,headers=h).status_code==200
    assert client.get(AUTH+'me',headers=victim).status_code==401


def test_geek_missing_experience(public,client,account,test_database):
    h,args=account
    with test_database() as db:
        db.get(SearchPreference,args['preference_id']).experience='noExperience'
        db.commit()
    data=client.get(BASE+'feed',headers=h,params=dict(args,source='geekjob')).json()
    assert data['items'][0]['source']=='geekjob'


def test_stale_timeout(monkeypatch):
    import httpx
    from collections import OrderedDict
    key = ('trudvsem','test','',0,5)
    monkeypatch.setattr(providers, '_cache', OrderedDict({key:(100,{'items':[1]})}))
    monkeypatch.setattr(providers, '_pause', {})
    monkeypatch.setattr(providers, 'monotonic', lambda:110)
    def timeout(*args):
        raise httpx.ConnectTimeout('test')
    monkeypatch.setattr(providers,'download',timeout)
    assert providers.read(*key)['stale']
    monkeypatch.setattr(providers, 'monotonic', lambda:521)
    assert providers.read(*key)=={'error':'timeout'}


def test_hh_token_pause(monkeypatch):
    import httpx, pytest
    from app.services import hh_service as hh
    calls=[]
    def denied(*args,**kwargs):
        calls.append(1)
        return httpx.Response(403,request=httpx.Request('POST','https://example.org'))
    monkeypatch.setattr(hh,'_application_token',None)
    monkeypatch.setattr(hh,'_token_backoff',0)
    monkeypatch.setattr(httpx,'post',denied)
    for _ in range(2):
        with pytest.raises(hh.HHServiceError,match='403'):
            hh.get_application_token()
    assert len(calls)==1
