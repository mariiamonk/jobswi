from app.services import semantic, providers
from app.db.models import FeedRun
from sqlalchemy import tuple_
from concurrent.futures import wait
from app.services.job_titles import normalize
import time
import uuid
from app.db.models import JobContent
from app.services import recommend
from app.services import geo, ranking
import re
from html import unescape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import SearchPreference, Vacancy
from app.db.user_vacancy import UserVacancy
from app.services.hh_service import HHServiceError
from app.services.search_cache import search_vacancies
from app.services.job_titles import get_title_terms, title_matches
import logging
from collections import Counter
from app.services.vacancy_service import save_vacancies


def clean_text(value: str | None) -> str:
    return ' '.join(unescape(re.sub(r'<[^>]+>', '', value or '')).split())


def get_ids(items: list[dict] | None) -> set[str]:
    return {str(item['id']) for item in (items or []) if item.get('id')}


def get_salary(item: dict) -> dict:
    return item.get('salary_range') or item.get('salary') or {}


def salary_matches(salary: dict, minimum: int | None, maximum: int | None) -> bool:
    if minimum is None and maximum is None:
        return True

    # Сравниваем только месячные зарплаты в рублях.
    mode = (salary.get('mode') or {}).get('id')
    if salary.get('currency') != 'RUR' or mode not in (None, 'MONTH'):
        return False

    lower = salary.get('from')
    upper = salary.get('to')
    if lower is None and upper is None:
        return False
    if minimum is not None and upper is not None and upper < minimum:
        return False
    if maximum is not None and lower is not None and lower > maximum:
        return False
    return True


def get_metro(item: dict) -> list[dict]:
    address = item.get('address') or {}
    stations = address.get('metro_stations') or []
    if not stations and address.get('metro'):
        stations = [address['metro']]
    return stations


def build_title_query(terms: list[str]) -> str:
    if not terms:
        return ''
    query = ' OR '.join(f'"{term}"' for term in terms)
    return f'NAME:({query})'


def calculate_match(
    item: dict,
    preference: SearchPreference,
    minimum: int | None,
    maximum: int | None,
    proximity: float | None = None,
    *, detail=None, snapshot=False,
):
    scores = {}
    text, actual_skills = "", set()
    actual = (item.get('experience') or {}).get('id')
    if preference.experience:
        scores['experience'] = ranking.experience_score(preference.experience, actual)

    wanted_metro = get_ids(preference.metro_stations)
    if wanted_metro:
        actual_metro = {
            str(station['station_id']) for station in get_metro(item)
            if station.get('station_id')
        }
        scores['metro'] = proximity if proximity is not None else (float(bool(wanted_metro & actual_metro)) if actual_metro else None)

    skills = {skill.strip().casefold() for skill in preference.skills if skill.strip()}
    if skills:
        snippet = item.get('snippet') or {}
        text = ' '.join([
            clean_text(item.get('name')),
            clean_text(snippet.get('requirement')),
            clean_text(snippet.get('responsibility')),
            clean_text(item.get('description')),
        ]).casefold()
        actual_skills = {
            skill['name'].strip().casefold()
            for skill in (item.get('key_skills') or []) if skill.get('name')
        }
        if detail and detail.get('description'):
            text = item['name'] + '\n' + detail['description']
            actual_skills.update(detail['skills'])

    if minimum is not None or maximum is not None:
        salary = get_salary(item)
        lower, upper = salary.get('from'), salary.get('to')
        # Полное совпадение, если известные границы подтверждают пожелания.
        full_match = (
            (minimum is None or (lower is not None and lower >= minimum))
            and (maximum is None or (upper is not None and upper <= maximum))
        )
        scores['salary'] = 1.0 if full_match else (
            0.5 if salary_matches(salary, minimum, maximum) else 0.0
        )

    if preference.work_format:
        formats = get_ids(item.get('work_format'))
        old_schedule = (item.get('schedule') or {}).get('id')
        if not formats and old_schedule == 'remote':
            formats.add('REMOTE')
        scores['work_format'] = float(preference.work_format in formats) if formats else None

    if preference.schedules:
        schedule = (item.get('schedule') or {}).get('id')
        scores['schedule'] = float(schedule in preference.schedules) if schedule else None

    if preference.employment_types:
        employment = (item.get('employment') or {}).get('id')
        matches = employment in preference.employment_types
        modern_employment = (item.get('employment_form') or {}).get('id')
        modern_map = {'FULL': 'full', 'PART': 'part', 'PROJECT': 'project', 'VOLUNTEER': 'volunteer'}
        if modern_map.get(modern_employment) in preference.employment_types:
            matches = True
        if item.get('internship') and 'probation' in preference.employment_types:
            matches = True
        scores['employment'] = float(matches) if employment or modern_employment or matches else None

    title = ranking.title_score(item['name'], preference)
    result = recommend.assess(scores, title, preference, text, actual_skills, bool(detail))
    return result if snapshot else result[:2]


def build_feed(
    db: Session,
    preference: SearchPreference,
    minimum: int | None,
    maximum: int | None,
    page: int,
    per_page: int,
    pages_per_batch: int = 1,
    radius_m: int = 1500,
    source: str = "all",
) -> dict:
    started = time.monotonic()
    terms = get_title_terms(preference)
    query = build_title_query(terms)
    if not query:
        return {'items': [], 'page': page, 'per_page': per_page, 'has_more': False}

    # Broaden the provider query using only the supplied skills, never the private focus text.
    neural = semantic.model() is not None
    ready = time.monotonic()
    skills = [semantic.normalize(t)[:50] for t in (preference.skills or []) if semantic.normalize(t)]
    if neural and preference.focus and len(skills) >= 2:
        query = '(' + query + ') OR ("' + '" AND "'.join(skills[:2]) + '")'
    area = int(preference.city_id) if (preference.city_id or '').isdigit() else None
    allowed = ranking.levels(preference.experience)
    candidates = {}
    excluded = Counter()
    scanned = 0
    cursor = page
    warning = None
    more = False
    sources = [k for k,on in providers.active().items() if on and source in ("all",k)]
    counts = {k: Counter() for k in sources}
    reasons = {k: Counter() for k in sources}
    errors = {}
    batch_page = page // pages_per_batch
    jobs = providers.launch(sources,preference,batch_page,per_page)
    hh_failure = None

    def ingest(provider, rows):
        nonlocal scanned
        for item in rows:
            scanned += 1
            counts[provider]['scanned'] += 1
            if not isinstance(item, dict) or not all(item.get(k) for k in ('id', 'name', 'alternate_url')):
                why = 'missing_fields'
            elif item.get('archived'):
                why = 'archived'
            elif not salary_matches(get_salary(item), minimum, maximum):
                why = 'salary' if get_salary(item) else 'missing_salary'
            elif not neural and not title_matches(item['name'], terms):
                why = 'title'
            elif (allowed and (item.get('experience') or {}).get('id') not in allowed
                  and not (provider in providers.it_sources.SOURCES
                           and not (item.get('experience') or {}).get('id'))):
                why = 'experience'
            elif (provider,str(item['id'])) in candidates:
                why = 'duplicate'
            else:
                candidates[provider,str(item['id'])] = item
                continue
            reasons[provider][why] += 1

    if 'hh' in sources:
        for _ in range(pages_per_batch):
            try:
                result = search_vacancies(text=query, area=area, page=cursor,
                                          per_page=per_page, experience=allowed)
            except HHServiceError as exc:
                errors['hh'] = 'rate_limit' if exc.retry_after else 'unavailable'
                hh_failure = exc
                break
            cursor += 1
            ingest('hh',result.get('items',[]))
            more = cursor < result.get('pages', 0)
            if not more:
                break
    futures = [f for f in jobs.values() if f]
    if futures:
        # A slow request can populate the cache after a mixed feed is returned.
        budget = max(providers.timeout_for(src) for src, f in jobs.items() if f)
        if candidates and 'hh' in sources:
            budget = min(budget, providers.timeout_for('superjob'))
        wait(futures, timeout=budget+.5)
    for provider, future in jobs.items():
        if not future or not future.done():
            errors[provider] = 'city_missing' if future is None else 'busy' if future is False else 'pending'
            continue
        try:
            result = future.result()
        except Exception as exc:
            # Do not log request URLs, headers or query contents.
            logging.getLogger('uvicorn.error').warning('provider %s: %s',provider,type(exc).__name__)
            errors[provider] = 'unexpected'
            continue
        if 'error' in result:
            errors[provider] = result['error']
            continue
        if result.get('stale'):
            errors[provider] = 'stale_timeout'
        reasons[provider].update(result['excluded'])
        filtered = sum(result['excluded'].values())
        scanned += filtered
        counts[provider]['scanned'] += filtered
        ingest(provider,result['items'])
        more |= result['more'] or batch_page+1 < providers.term_count(preference)
    failed = len(errors)==len(sources) and cursor==page and 'stale_timeout' not in errors.values()
    unavailable = [providers.NAMES[k] for k,v in errors.items() if v != 'pending']
    if unavailable:
        warning = 'Не удалось загрузить часть вакансий (' + ', '.join(unavailable) + ').'
    elif 'pending' in errors.values():
        warning = 'Часть площадок ещё отвечает. Чтобы увидеть их вакансии, повтори поиск чуть позже.'
    if jobs:
        cursor = page + pages_per_batch

    fetched = time.monotonic()
    for provider in sources:
        items_to_save = []
        for (src,_),item in candidates.items():
            if src != provider:
                continue
            snippet = item.get('snippet') or {}
            description = item.get('description') or snippet.get('responsibility') or snippet.get('requirement')
            items_to_save.append({**item,'salary':get_salary(item),
                                  'description':clean_text(description) if src=='hh' else description})
        if items_to_save:
            save_vacancies(db,items_to_save,source=provider)
    vacancies = db.scalars(select(Vacancy).where(
        tuple_(Vacancy.source,Vacancy.external_id).in_(list(candidates)),
        Vacancy.is_hidden.is_(False))).all() if candidates else []
    saved = {(v.source,v.external_id):v for v in vacancies}
    seen_ids = set(db.scalars(select(UserVacancy.vacancy_id).where(
        UserVacancy.user_id == preference.user_id,
        UserVacancy.vacancy_id.in_([vacancy.id for vacancy in vacancies]),
    )).all()) if vacancies else set()
    batch_id = uuid.uuid4().hex
    full = {row.vacancy_id: row.payload for row in db.scalars(select(JobContent).where(
        JobContent.vacancy_id.in_([v.id for v in vacancies]), JobContent.fetched > time.time()-recommend.TTL
    ))} if vacancies else {}
    for v in vacancies:
        if v.source!='hh' and v.description:
            full[v.id] = dict(description=v.description,skills=[],archived=False)
    docs = {}
    for key, row in candidates.items():
        local = saved.get(key)
        if local and local.id not in seen_ids:
            detail = full.get(local.id)
            docs[key] = (row['name'], semantic.document(row, detail), bool(detail))
    before_encoding = time.monotonic()
    comparisons = semantic.compare(preference, docs)
    encoded = time.monotonic()
    cards = []
    wanted = get_ids(preference.metro_stations)
    catalogs = {}
    for key, item in candidates.items():
        provider,external_id = key
        vacancy = saved.get(key)
        if vacancy is None:
            reasons[provider]['hidden'] += 1
            continue
        if vacancy.id in seen_ids:
            reasons[provider]['seen'] += 1
            continue
        similarity = comparisons[key]
        direct = title_matches(item['name'], terms)
        if not direct and not (similarity['role'] is not None and
                               (similarity['role'] >= .65 or
                                (similarity['role'] >= .42 and similarity['affinity'] >= .55))):
            reasons[provider]['title'] += 1
            continue
        if similarity['reject']:
            reasons[provider]['context'] += 1
            continue
        address = item.get('address') or {}
        city = str(area or (item.get('area') or {}).get('id') or '')
        if wanted and geo.point(address) and city and city not in catalogs and len(catalogs) < 3:
            catalogs[city] = geo.stations(city)
        location = geo.locate(address, catalogs.get(city, []), wanted, radius_m)
        location['address'] = address.get('raw') or ', '.join(
            str(address[k]) for k in ('city', 'street', 'building') if address.get(k))
        detail = full.get(vacancy.id)
        if detail and detail['archived']:
            reasons[provider]['archived'] += 1
            continue
        score, matched, features, summary = calculate_match(
            item, preference, minimum, maximum, location['factor'], detail=detail, snapshot=True)
        score = semantic.apply(features, similarity)
        salary = get_salary(item)
        snippet = item.get('snippet') or {}
        cards.append({
            'id': vacancy.id,
            'external_id': external_id, 'source': provider,
            'name': vacancy.name,
            'url': vacancy.url,
            'employer_name': vacancy.employer_name,
            'area_name': vacancy.area_name,
            'salary_from': vacancy.salary_from,
            'salary_to': vacancy.salary_to,
            'salary_currency': vacancy.salary_currency,
            'salary_gross': vacancy.salary_gross,
            'salary_mode': (salary.get('mode') or {}).get('id'),
            'experience': vacancy.experience,
            'employment': vacancy.employment,
            'schedule': vacancy.schedule,
            'work_formats': item.get('work_format') or [],
            'metro_stations': [{k: s.get(k) for k in ('station_id', 'station_name', 'hex_color')}
                               for s in get_metro(item)],
            'address': location['address'],
            'description': vacancy.description,
            'key_skills': [skill['name'] for skill in (item.get('key_skills') or []) if skill.get('name')],
            'requirements': clean_text(snippet.get('requirement')),
            'responsibilities': clean_text(snippet.get('responsibility')),
            'match_score': score, 'skill_info': summary, '_features': features,
            'matched_criteria': matched,
        })

    cards.sort(key=lambda card: card['match_score'] or 0, reverse=True)
    unique, signatures = [], {}
    for card in cards:
        provider = card['source']
        sig = tuple(normalize(card[k] or '') for k in ('name','employer_name','area_name','address'))
        if all(sig) and sig in signatures and signatures[sig]!=provider:
            reasons[provider]['cross_duplicate']+=1
            continue
        signatures[sig]=provider
        unique.append(card)
        counts[provider]['returned']+=1
    cards = unique
    for i, card in enumerate(cards):
        features = card.pop('_features')
        card['refine'] = card['source'] not in providers.it_sources.SOURCES and i < 6 and not features['full'] and bool(preference.skills or preference.focus or neural)
        card['ticket'] = recommend.receipt(preference.user_id, preference.id, card['id'],
                                            batch_id, features, card['refine'])
    mode = next(iter(comparisons.values()))['mode'] if comparisons else ('minilm' if neural else 'lexical')
    elapsed = round((time.monotonic()-started)*1000)
    for provider in sources:
        excluded.update(reasons[provider])
        db.add(FeedRun(created=int(time.time()),source=provider,scanned=counts[provider]['scanned'],
                       returned=counts[provider]['returned'],error=errors.get(provider),
                       elapsed_ms=elapsed,excluded=dict(reasons[provider])))
    db.commit()
    if failed:
        raise hh_failure or HHServiceError("Не удалось получить вакансии. Попробуй позже.")
    stats = dict(search_mode=mode, scanned=scanned, returned=len(cards), pages=cursor-page, excluded=dict(excluded))
    stats['ms'] = dict(model=round((ready-started)*1000), search=round((fetched-ready)*1000),
                       vectors=round((encoded-before_encoding)*1000),
                       total=round((time.monotonic()-started)*1000))
    logging.getLogger('uvicorn.error').info('feed %s partial=%s', stats, bool(warning))
    return {
        'items': cards,
        'diagnostics': stats,
        'check_first': bool((preference.focus or '').strip()),
        'warning': warning,
        'next_page': cursor,
        'page': page,
        'per_page': per_page,
        'has_more': more,
    }
