"""Small public listings only. No account, cookies, or vacancy detail requests."""
import re
from html.parser import HTMLParser
from threading import Lock
from time import monotonic
from types import SimpleNamespace
from xml.etree import ElementTree

import httpx

from app.services.job_titles import get_title_terms, normalize, title_matches

SOURCES = {'habr': 'Хабр Карьера', 'geekjob': 'GeekJob'}
_geek_lock = Lock()
_snapshot = (0, [])
_retry = 0


def listing(source, key, title, company, location, remote, tags=''):
    base = 'https://career.habr.com/vacancies/' if source == 'habr' else 'https://geekjob.ru/vacancy/'
    return dict(source=source, id=key, alternate_url=base+key, name=title.strip()[:255],
                employer={'name': company.strip()[:255]}, area={'name': location.strip()[:255]},
                description=tags, snippet={'requirement': tags, 'responsibility': ''},
                experience={}, salary={}, address={}, employment={},
                schedule={'id': 'remote', 'name': 'Удалённо'} if remote else {},
                work_format=[{'id': 'REMOTE', 'name': 'Удалённо'}] if remote else [])


def habr(body):
    text = body.decode('utf-8-sig')
    if re.search(r'<!DOCTYPE|<!ENTITY', text, re.I):
        raise ValueError('DTD')
    try:
        channel = ElementTree.fromstring(text).find('channel')
    except ElementTree.ParseError as exc:
        raise ValueError('rss') from exc
    if channel is None or not channel.findtext('title'):
        raise ValueError('channel')
    rows = []
    items = channel.findall('item')
    for item in items[:50]:
        key = re.fullmatch(r'https://career\.habr\.com/vacancies/([0-9]{1,20})/?',
                           item.findtext('link', '').strip())
        title = re.fullmatch(r'Требуется «(.+)»(?: \((.*)\))?', item.findtext('title', '').strip())
        if not key or not title or not title[1].strip():
            continue
        location = ', '.join(x for x in (title[2] or '').split(', ') if not re.search(r'\d|₽', x))
        details = item.findtext('description', '')
        tags = details.partition('Требуемые навыки:')[2].strip().rstrip('.')
        rows.append(listing('habr', key[1], title[1], item.findtext('author', ''),
                            location, 'можно удаленно' in normalize(details), tags[:480]))
    if items and not rows:
        raise ValueError('rss format')
    return rows


class GeekListings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.inside = False
        self.row = None
        self.field = None
        self.links = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get('class') or '').split()
        href = attrs.get('href') or ''
        if tag == 'a' and href.startswith('/vacancies/'):
            self.links.add(href)
        if tag == 'ul' and attrs.get('id') == 'serplist':
            self.inside = True
        if not self.inside:
            return
        if tag == 'li' and 'collection-item' in classes:
            self.row = {'company': '', 'title': '', 'location': '', 'remote': False}
        if self.row is None:
            return
        if tag == 'a' and 'title' in classes:
            self.field = 'title'
            self.row['key'] = re.fullmatch(r'/vacancy/([0-9a-f]{24})/?', href)
        elif tag == 'p' and 'company-name' in classes:
            self.field = 'company'
        elif tag == 'a' and href.startswith('/vacancy/') and not self.field and not self.row['title']:
            self.field = 'location'
        elif tag == 'br' or 'salary' in classes:
            self.field = None
        if 'remote-label' in classes:
            self.row['remote'] = True

    def handle_data(self, data):
        if self.row and self.field:
            self.row[self.field] += data

    def handle_endtag(self, tag):
        if tag in ('p', 'a', 'li', 'ul'):
            self.field = None
        if tag == 'ul':
            self.inside = False
        if tag == 'li' and self.row:
            r = self.row
            if r.get('key') and r['title'].strip():
                self.rows.append(listing('geekjob', r['key'][1], r['title'], r['company'],
                                         r['location'], r['remote']))
            self.row = None


def fetch(url, timeout, params=None):
    with httpx.stream('GET', url, params=params, timeout=timeout, follow_redirects=False,
                      headers={'User-Agent': 'JobSwi/1.0', 'Accept-Encoding': 'identity'}) as response:
        response.raise_for_status()
        data = bytearray()
        for block in response.iter_bytes():
            data.extend(block)
            if len(data) > 2_000_000:
                raise ValueError('size')
        return bytes(data)


def geekjob(timeout, fresh=False):
    global _snapshot, _retry
    with _geek_lock:
        if not fresh and monotonic() < _snapshot[0]:
            return _snapshot[1]
        if monotonic() < _retry:
            raise httpx.ReadTimeout('cooldown')
        _retry = monotonic()+60
        rows = []
        deadline = monotonic()+timeout
        for page in range(1, 4):
            path = '/vacancies' if page == 1 else f'/vacancies/{page}'
            parser = GeekListings()
            try:
                parser.feed(fetch('https://geekjob.ru'+path, max(.2, deadline-monotonic())).decode())
                parser.close()
                if not parser.rows:
                    raise ValueError('html format')
            except (ValueError, httpx.HTTPError):
                if not rows:
                    raise
                break
            rows.extend(parser.rows)
            if f'/vacancies/{page+1}' not in parser.links or monotonic() >= deadline:
                break
        _snapshot = (monotonic()+600, rows)
        return rows


def search(source, term, city, page, size, timeout):
    start = page*size
    if start >= (50 if source == 'habr' else 60):
        rows = []
    elif source == 'habr':
        rows = habr(fetch('https://career.habr.com/vacancies/rss', timeout,
                          {'q': term, 'page': 1, 'per_page': 25}))
    else:
        rows = geekjob(timeout)
    terms = get_title_terms(SimpleNamespace(position=term, positions=[]))
    selected = {}
    from collections import Counter
    reasons = Counter()
    for row in rows:
        locations = {normalize(x.removeprefix('г. ').strip()) for x in row['area']['name'].split(',')}
        if 'moscow' in locations:
            locations.add('москва')
        if city and normalize(city) not in locations:
            reasons['city'] += 1
            continue
        if source == 'geekjob' and terms and not title_matches(row['name'], terms):
            reasons['title'] += 1
            continue
        if row['id'] in selected:
            reasons['duplicate'] += 1
        selected[row['id']] = row
    items = list(selected.values())[start:start+size]
    skipped = len(rows)-len(selected) if not page else 0
    return dict(items=items, more=start+size < len(selected), scanned=len(items)+skipped,
                excluded=dict(reasons) if skipped else {})
