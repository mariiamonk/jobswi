"""Ranking receipts bind an observed impression to a server-produced feature vector."""
import hmac
import re
import time
import uuid
from html import unescape
from threading import BoundedSemaphore, Lock

import jwt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.db.models import Exposure, JobContent, Vacancy
from app.services import evidence, hh_service, ranking

KEY = hmac.digest(settings.secret_key.encode(), b'jobswi-rank-v2', 'sha256')
TTL = 6 * 3600
_locks = [Lock() for _ in range(64)]
_slots = BoundedSemaphore(2)


def assess(scores, title, pref, text, tags, full):
    info = evidence.evidence(pref.skills or [], text, tags)
    if pref.skills:
        scores['skills'] = info['value']
    score, matched = ranking.combine(scores, pref.priority_order, title)
    features = dict(version='rules-2', criteria=scores, title=title, score=score,
                    full=full, interest=info['interest'], coverage=info['coverage'],
                    priority=pref.priority_order or [])
    summary = {k: info[k] for k in ('matched','missing','optional')}
    return score, matched, features, summary


def receipt(user_id, profile_id, vacancy_id, batch, features, warm):
    return jwt.encode(dict(uid=user_id, pid=profile_id, vid=vacancy_id, batch=batch,
                           jti=uuid.uuid4().hex, exp=int(time.time())+14400,
                           features=features, warm=warm), KEY, algorithm='HS256')


def verify(token, uid):
    try:
        payload = jwt.decode(token, KEY, algorithms=['HS256'])
    except jwt.InvalidTokenError:
        raise HTTPException(422, 'Истёк срок действия карточки') from None
    if payload['uid'] != uid:
        raise HTTPException(403, 'Чужая карточка')
    return payload


def track(db, payload, position, event):
    now = int(time.time())
    key = payload['jti']
    row = db.get(Exposure, key)
    if row is None:
        row = Exposure(id=key, user_id=payload['uid'], profile_id=payload['pid'],
                       vacancy_id=payload['vid'], batch=payload['batch'], position=position,
                       features=payload['features'], shown=now)
        try:
            with db.begin_nested():
                db.add(row)
                db.flush()
        except IntegrityError:
            row = db.get(Exposure, key)
            if row is None:
                return
    if event in ('details', 'source_click') and getattr(row, event) is None:
        setattr(row, event, now)
    if event in ('saved', 'skipped') and row.outcome is None:
        row.outcome, row.decided = event, now


def parse(data):
    text = re.sub(r'<(?:br|/?(?:p|div|ul|ol|h[1-6]))\b[^>]*>', '\n', data.get('description') or '', flags=re.I)
    text = re.sub(r'<li\b[^>]*>', '\n• ', text, flags=re.I)
    text = unescape(re.sub(r'<[^>]+>', '', text))
    return {'description': '\n'.join(line.strip() for line in text.splitlines() if line.strip()),
            'skills': [x['name'] for x in data.get('key_skills') or [] if x.get('name')],
            'archived': bool(data.get('archived'))}


def content(db, vid, background=False):
    with _locks[vid % len(_locks)]:
        vacancy = db.scalar(select(Vacancy).where(
            Vacancy.id == vid, Vacancy.is_hidden.is_(False)))
        if not vacancy:
            raise HTTPException(404, 'Вакансия недоступна')
        if vacancy.source != 'hh':
            return dict(description=vacancy.description or '',skills=[],archived=vacancy.is_open is False)
        external = vacancy.external_id
        cached = db.get(JobContent, vid)
        if cached and cached.fetched > time.time()-TTL:
            return cached.payload
        db.close()
        if background and not _slots.acquire(blocking=False):
            raise HTTPException(503, 'Загрузка отложена')
        try:
            data = hh_service.get_vacancy(external)
        except hh_service.HHServiceError as exc:
            raise HTTPException(429 if exc.retry_after else 502, str(exc),
                                headers={'Retry-After':str(exc.retry_after)} if exc.retry_after else None) from exc
        finally:
            if background:
                _slots.release()
        if not data:
            raise HTTPException(404, 'Вакансия больше недоступна')
        result = parse(data)
        if result['description'] or result['archived']:
            db.merge(JobContent(vacancy_id=vid, payload=result, fetched=int(time.time())))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
        return result
