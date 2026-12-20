"""Public vacancy fields only. No sessions, account data or model calls in workers."""
from collections import OrderedDict, Counter
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import re
from threading import Lock, BoundedSemaphore
from time import monotonic
from urllib.parse import urlsplit, urlunsplit

import httpx
from app.core.config import settings
from app.services import it_sources
from app.services.hh_service import retry_delay
from app.services.job_titles import normalize

NAMES = {'hh': 'hh.ru', 'trudvsem': 'Работа России', 'superjob': 'SuperJob', **it_sources.SOURCES}
REGIONS = {'москва': '7700000000000', 'санкт петербург': '7800000000000'}
_pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix='vacancies')
_slots = BoundedSemaphore(12)
_lock = Lock()
_stripes = [Lock() for _ in range(32)]
_cache = OrderedDict()
_pause = {}


def active():
    return {'hh': True, 'trudvsem': settings.trudvsem_enabled,
            'superjob': bool(settings.superjob_key.strip()),
            'habr': settings.habr_enabled, 'geekjob': settings.geekjob_enabled}


def plain(value, size=24000):
    if not isinstance(value, str):
        return ''
    return ' '.join(unescape(re.sub('<[^>]*>', ' ', value[:size*2])).replace('\x00', '').split())[:size]


def obj(x):
    return x if isinstance(x, dict) else {}


def number(x):
    try:
        n = int(float(x))
        return n if 0 < n <= 2147483647 else None
    except (TypeError, ValueError, OverflowError):
        return None


def link(url, host):
    p = urlsplit(url)
    if p.scheme not in ('http','https') or not (p.hostname == host or (p.hostname or '').endswith('.'+host)):
        return ''
    if p.username or p.password or '\\' in url or len(url)>1000:
        return ''
    return urlunsplit(('https',p.hostname,p.path,p.query,''))


def experience(value):
    text = normalize(str(value))
    if text in ('0','без опыта','без опыта работы','не требуется','опыт работы не требуется','не имеет значения','опыт не требуется','нет опыта'):
        return {'id':'noExperience','name':'Без опыта'}
    found = re.search(r'\b(\d+)\b', text)
    if not found:
        return {'name': plain(value,100)}
    years = int(found[1])
    if not years:
        return {}
    code = 'between1And3' if years<3 else 'between3And6' if years<6 else 'moreThan6'
    return {'id':code,'name': plain(value,100) if not text.isdigit() else f'Опыт от {years} г.'}


def adapt(source, raw, city):
    if source == 'trudvsem':
        v = raw['vacancy']
        req = obj(v.get('requirement'))
        addresses = obj(v.get('addresses')).get('address') or []
        if isinstance(addresses,dict):
            addresses = [addresses]
        address = obj(addresses[0]) if addresses else {}
        location = plain(address.get('location'),500)
        region = plain(obj(v.get('region')).get('name'),255)
        if city and not any(normalize(part).removeprefix('г ').removeprefix('город ').removesuffix(' город').removesuffix(' г') == normalize(city)
                            for part in [region,*location.split(',')]):
            return None
        place = city or region
        title = v.get('job-name') or v.get('job_name') or v.get('name')
        company = obj(v.get('company')).get('name')
        url = link(v.get('vac_url') or v.get('vacancy_url') or '', 'trudvsem.ru')
        lo, hi, currency = v.get('salary_min'),v.get('salary_max'),'RUR'
        unit = normalize(plain(v.get('currency'),10))
        if unit and unit not in ('руб','рубль','рубли','рублей','rub','rur'):
            currency = unit.upper()
        duties = plain(v.get('duty') or v.get('responsibilities'))
        needs = '\n'.join(dict.fromkeys(
            field for field in (plain(v.get('requirements')), plain(v.get('qualification')),
                                plain(req.get('qualification')), plain(req.get('education')))
            if field and field != '-'))
        other = plain(v.get('other_info') or v.get('additional_info'))
        exp = experience(req.get('experience'))
        schedule, employment = plain(v.get('schedule'),100),plain(v.get('employment'),100)
        lat,lon = address.get('lat'),address.get('lng',address.get('lon'))
    else:
        v = raw
        place = plain(obj(v.get('town')).get('title'),255)
        if city and normalize(place)!=normalize(city):
            return None
        title, company = v.get('profession'),v.get('firm_name')
        location = plain(v.get('address'),500)
        url = link(v.get('link') or '', 'superjob.ru')
        lo,hi = v.get('payment_from'),v.get('payment_to')
        currency = plain(v.get('currency'),10).upper()
        if currency in ('RUB','РУБ','РУБЛИ'):
            currency='RUR'
        duties, needs = plain(v.get('work')),plain(v.get('candidat'))
        other = plain(v.get('compensation')) or (plain(v.get('vacans')) if not duties and not needs else '')
        exp = experience(obj(v.get('experience')).get('title'))
        schedule = plain(obj(v.get('place_of_work')).get('title'),100)
        employment = plain(obj(v.get('type_of_work')).get('title'),100)
        lat,lon = v.get('latitude'),v.get('longitude')
    key = str(v.get('id') or '')
    if not re.fullmatch(r'[\w.-]{1,100}',key) or not plain(title) or not url:
        raise ValueError('missing fields')
    remote = 'удален' in normalize(schedule) or 'дистанц' in normalize(schedule)
    kind = {'полная занятость':'full','частичная занятость':'part','стажировка':'probation'}.get(normalize(employment))
    return dict(id=key, source=source, name=plain(title,255), alternate_url=url,
                employer={'name':plain(company,255)}, area={'name':place},
                salary={'from':number(lo),'to':number(hi),'currency':currency or None},
                description='\n\n'.join(x for x in [duties,needs,other] if x),
                snippet={'responsibility':duties[:320],'requirement':needs[:320]},
                address={'raw':location,'lat':lat,'lng':lon}, experience=exp,
                employment={'name':employment,'id':kind},schedule={'name':schedule,'id':'remote' if remote else None},
                work_format=[{'id':'REMOTE','name':'Удалённо'}] if remote else [])


def timeout_for(source):
    if source == 'trudvsem':
        return max(1, min(45, settings.trudvsem_timeout))
    return max(1, min(8, settings.provider_timeout))


def download(source, term, city, page, size):
    if source in it_sources.SOURCES:
        try:
            return it_sources.search(source, term, city, page, size, timeout_for(source))
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429:
                with _lock:
                    _pause[source] = monotonic()+retry_delay(exc.response.headers.get('Retry-After'))
            raise
    if source not in ('trudvsem', 'superjob'):
        raise ValueError('unknown source')
    headers = {'Accept':'application/json','User-Agent':'JobSwi/1.0'}
    if source == 'trudvsem':
        url = 'https://opendata.trudvsem.ru/api/v1/vacancies'
        region = REGIONS.get(normalize(city))
        if region:
            url += '/region/'+region
        params = dict(text=term,offset=page*size if settings.trudvsem_record_offset else page,limit=size)
    else:
        url = 'https://api.superjob.ru/2.0/vacancies/'
        headers['X-Api-App-Id'] = settings.superjob_key.strip()
        params = dict(keyword=term,page=page,count=size)
        if city:
            params['town'] = city
    response = httpx.get(url, params=params, headers=headers,timeout=timeout_for(source),
                         follow_redirects=False)
    if response.status_code == 429:
        delay = retry_delay(response.headers.get('Retry-After'))
        with _lock:
            _pause[source] = max(_pause.get(source,0),monotonic()+delay)
    response.raise_for_status()
    data = response.json()
    if source == 'trudvsem':
        if str(data.get('status','200'))!='200':
            raise ValueError('status')
        rows = data['results'].get('vacancies')
        if rows is None and str(obj(data.get('meta')).get('total')) == '0':
            rows = []
        total = data.get('meta',{}).get('total')
        more = (page+1)*size < min(10000,int(total)) if total is not None else len(rows)>=size
    else:
        rows = data['objects']
        more = bool(data.get('more',len(rows)>=size))
    if not isinstance(rows,list):
        raise ValueError('schema')
    items, excluded = [], Counter()
    for raw in rows[:size]:
        try:
            item = adapt(source,raw,city)
            if item:
                items.append(item)
            else:
                excluded['city']+=1
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):
            excluded['invalid']+=1
    if rows and not items and excluded['invalid']==len(rows):
        raise ValueError('schema')
    return dict(items=items,more=more and bool(rows),excluded=dict(excluded),scanned=min(size,len(rows)))


def read(source, term, city, page, size):
    key = (source,term,city,page,size)
    with _stripes[hash(key)%len(_stripes)]:
        with _lock:
            if key in _cache and _cache[key][0]>monotonic():
                return dict(_cache[key][1],cached=True)
            if _pause.get(source,0)>monotonic():
                return {'error':'rate_limit'}
        try:
            try:
                result = download(*key)
            except (httpx.ConnectError, httpx.RemoteProtocolError, httpx.HTTPStatusError) as failure:
                if isinstance(failure, httpx.HTTPStatusError) and (
                    failure.response.status_code not in (502, 503, 504)
                    or 'Retry-After' in failure.response.headers
                ):
                    raise
                if source != 'trudvsem':
                    raise
                from time import sleep
                sleep(.35)
                result = download(*key)
        except httpx.TimeoutException:
            with _lock:
                old = _cache.get(key)
                if source == 'trudvsem' and old and old[0] + 420 > monotonic():
                    return dict(old[1], cached=True, stale=True)
            return {'error':'timeout'}
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            return {'error':'rate_limit' if status==429 else f'http_{status}'}
        except httpx.HTTPError:
            return {'error':'network'}
        except (ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError):
            return {'error':'schema'}
        with _lock:
            _cache[key]=(monotonic()+180,result)
            _cache.move_to_end(key)
            if len(_cache)>48:
                _cache.popitem(last=False)
        return result


def launch(sources, pref, page, size):
    city = pref.city_name or {'1':'Москва','2':'Санкт-Петербург'}.get(str(pref.city_id),'')
    terms = list(dict.fromkeys(t.strip() for t in [pref.position,*(pref.positions or [])] if t and t.strip()))[:3]
    jobs = {}
    if not terms:
        return jobs
    for source in sources:
        if source=='hh':
            continue
        if pref.city_id and not city:
            jobs[source] = None
        elif _slots.acquire(blocking=False):
            f = _pool.submit(read,source,terms[page%len(terms)],city,page//len(terms),size)
            f.add_done_callback(lambda _: _slots.release())
            jobs[source]=f
        else:
            jobs[source]=False
    return jobs


def term_count(pref):
    return min(3,len(set(t.strip() for t in [pref.position,*(pref.positions or [])] if t and t.strip())))


def verify_listing(source, external_id, original_url):
    """Use only the configured API host. Empty searches do not prove closure."""
    from app.services.hh_service import HHServiceError
    if source not in ('trudvsem', 'superjob'):
        raise HHServiceError('Проверь объявление по ссылке на площадку.')
    if not active().get(source):
        raise HHServiceError('Площадка отключена в настройках сервера')
    if not re.fullmatch(r'[\w-]{1,100}', external_id):
        raise HHServiceError('Некорректный номер вакансии')
    headers = {'Accept':'application/json','User-Agent':'JobSwi/1.0'}
    params = {}
    if source=='trudvsem':
        path = urlsplit(original_url).path
        match = re.fullmatch(r'/vacancy/card/([\w-]{1,100})/([\w-]{1,100})/?',path)
        if not match or match[2]!=external_id:
            raise HHServiceError('Код работодателя отсутствует. Открой объявление по ссылке.')
        url = f'https://opendata.trudvsem.ru/api/v1/vacancies/vacancy/{match[1]}/{external_id}'
    else:
        url = 'https://api.superjob.ru/2.0/vacancies/'
        headers['X-Api-App-Id'] = settings.superjob_key.strip()
        params['id_vacancy'] = external_id
    with _lock:
        if _pause.get(source,0)>monotonic():
            raise HHServiceError('Площадка временно ограничила запросы')
    try:
        response = httpx.get(url, params=params, headers=headers,
                             timeout=timeout_for(source),follow_redirects=False)
        if response.status_code==429:
            with _lock:
                _pause[source] = monotonic()+retry_delay(response.headers.get('Retry-After'))
        response.raise_for_status()
        data = response.json()
        if source=='trudvsem':
            if str(data.get('status','200'))!='200':
                raise ValueError
            result=data['results']
            rows = [result] if 'vacancy' in result else result['vacancies']
        else:
            rows=data['objects']
        for raw in rows:
            item = adapt(source,raw,'')
            if item['id']==external_id:
                with _lock:
                    for key in list(_cache):
                        if key[0]==source:
                            del _cache[key]
                return item
    except (httpx.HTTPError,ValueError,TypeError,KeyError,AttributeError,IndexError):
        pass
    raise HHServiceError('Площадка не подтвердила актуальность. Статус оставлен прежним.')
