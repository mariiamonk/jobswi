import httpx
import pytest
from app.services import hh_service as hh
from app.scripts import check_sources as checks


def response(code, body):
    return httpx.Response(code, json=body, request=httpx.Request('GET', 'https://example.org/'))


@pytest.mark.parametrize('error,expected', [('token_expired',True), ('bad_authorization',True),
                                            ('user_auth_expected',False), ('other',False)])
def test_retry_limit(error,expected,monkeypatch):
    monkeypatch.setattr(hh,'_application_token','previous')
    monkeypatch.setattr(hh,'_resume_at',0)
    calls=[]
    def mock_get(*a,**kw):
        calls.append(kw['headers']['Authorization'])
        if len(calls)==1:
            return response(403,{'errors':[{'type':'oauth','value':error}]})
        return response(200,{'items':[]})
    monkeypatch.setattr(httpx,'get',mock_get)
    monkeypatch.setattr(httpx,'post',lambda *a,**kw:response(200,{'access_token':'fresh'}))
    if expected:
        hh.search_vacancies('QA')
        assert calls==['Bearer previous','Bearer fresh']
    else:
        with pytest.raises(hh.HHServiceError):
            hh.search_vacancies('QA')
        assert calls==['Bearer previous']


def test_diagnostics(monkeypatch,capsys):
    monkeypatch.setattr(hh,'_application_token',None)
    monkeypatch.setattr(httpx,'post',lambda *a,**kw:response(403,{'secret':'never-print'}))
    assert not checks.probe('hh')
    out=capsys.readouterr().out
    assert 'получение токена' in out and 'HTTP 403' in out and 'never-print' not in out
    def timeout(*a,**kw):
        raise httpx.ReadTimeout('never-print')
    monkeypatch.setattr(httpx,'get',timeout)
    assert not checks.probe('trudvsem')
    out=capsys.readouterr().out
    assert 'ReadTimeout' in out and 'never-print' not in out
