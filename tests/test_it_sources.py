import httpx
import pytest
from app.services import it_sources as it, providers as p
from test_multisource import account, BASE

RSS = """<rss><channel><title>Jobs</title><item>
<title>Требуется «QA» (Москва, до 180 000 ₽)</title>
<link>https://career.habr.com/vacancies/123</link><author>Example</author>
<description>Можно удалённо. Требуемые навыки: #Python, #SQL.</description>
</item></channel></rss>""".encode()
HTML = b"""<ul id="serplist"><li class="collection-item avatar">
<div><a href="/vacancy/123456789012345678901234">Moscow<br>100</a></div>
<p><a class="title" href="/vacancy/123456789012345678901234">QA engineer</a></p>
<p class="company-name"><a>Acme</a></p><span class="remote-label">remote</span>
</li></ul>"""


@pytest.fixture
def public(monkeypatch):
    calls = []
    def fetch(url, timeout, params=None):
        calls.append(url)
        if 'habr' in url:
            return RSS
        return HTML.replace(b'Moscow','Москва'.encode())
    monkeypatch.setattr(it, 'fetch', fetch)
    monkeypatch.setattr(it, '_snapshot', (0, []))
    monkeypatch.setattr(it, '_retry', 0)
    monkeypatch.setattr(p, '_cache', p.OrderedDict())
    monkeypatch.setattr(p, '_pause', {})
    monkeypatch.setattr(p.settings, 'habr_enabled', True)
    monkeypatch.setattr(p.settings, 'geekjob_enabled', True)
    return calls


@pytest.mark.parametrize('source', ['habr', 'geekjob'])
def test_public_feed(public, client, account, source):
    h, args = account
    assert source in client.get(BASE+'sources', headers=h).json()
    response = client.get(BASE+'feed', headers=h, params=dict(args, source=source))
    assert response.status_code == 200
    card, = response.json()['items']
    assert card['source'] == source and not card['refine']
    assert card['url'].startswith('https://')
    assert not p.download(source, 'QA', 'Тула', 0, 20)['items']


def test_geek_cache(public):
    assert not p.download('geekjob', 'продавец', '', 0, 5)['items']
    row, = p.download('geekjob', 'QA', '', 0, 5)['items']
    assert row['employer']['name'] == 'Acme' and row['schedule']['id'] == 'remote'
    assert len(public) == 1


@pytest.mark.parametrize('bad', [b'<!DOCTYPE rss>'+RSS, b'<rss>', RSS.replace(b'career.habr.com', b'other')])
def test_bad_rss(bad):
    with pytest.raises(ValueError):
        it.habr(bad)


def test_wrong_html(public, monkeypatch):
    monkeypatch.setattr(it, 'fetch', lambda *args: HTML.replace(b'/vacancy/', b'//other/'))
    assert p.read('geekjob', 'QA', '', 0, 20) == {'error':'schema'}


def test_rate_limit(public, monkeypatch):
    def limited(url, timeout, params):
        httpx.Response(429, request=httpx.Request('GET', url)).raise_for_status()
    monkeypatch.setattr(it, 'fetch', limited)
    assert p.read('habr', 'QA', '', 0, 10) == {'error': 'rate_limit'}
    assert 'habr' in p._pause
