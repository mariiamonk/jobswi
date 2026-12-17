from app.services import semantic, providers
from app.services import recommend
from pydantic import Field
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import get_current_user
from app.db.models import SearchPreference, User, Vacancy
from app.db.session import get_db
from app.db.user_vacancy import UserVacancy
from app.services.hh_service import (
    HHServiceError,
    search_vacancies,
)
from app.services.vacancy_service import save_vacancies
from app.services.feed_service import build_feed


router = APIRouter(
    prefix="/api/v1/vacancies",
    tags=["Vacancies"],
)


@router.get("")
def get_vacancies(
    text: str = Query(min_length=2, max_length=100),
    area: int | None = Query(default=None, ge=1),
    page: int = Query(default=0, ge=0),
    per_page: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Ищет вакансии на HeadHunter и сохраняет их в базе."""

    try:
        result = search_vacancies(
            text=text,
            area=area,
            page=page,
            per_page=per_page,
        )

        items = result.get("items", [])
        save_vacancies(db, items)

        external_ids = [str(item.get("id")) for item in items if item.get("id")]
        hidden_ids = set(db.scalars(
            select(Vacancy.external_id).where(
                Vacancy.source == "hh",
                Vacancy.external_id.in_(external_ids),
                Vacancy.is_hidden.is_(True),
            )
        ).all()) if external_ids else set()
        result["items"] = [
            item for item in items if str(item.get("id")) not in hidden_ids
        ]
        return result

    except HHServiceError as error:
        raise HTTPException(
            status_code=429 if error.retry_after else 502, headers={"Retry-After": str(error.retry_after)} if error.retry_after else None,
            detail=str(error),
        ) from error


@router.get("/saved")
def get_saved_vacancies(
    page: int = Query(default=0, ge=0),
    per_page: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Возвращает сохранённые вакансии из базы данных."""

    query = (
        select(Vacancy)
        .where(
            Vacancy.is_open.is_(True),
            Vacancy.is_hidden.is_(False),
        )
        .order_by(
            Vacancy.published_at.desc().nullslast(),
            Vacancy.id.desc(),
        )
        .offset(page * per_page)
        .limit(per_page)
    )

    vacancies = db.scalars(query).all()

    return {
        "items": [
            {
                "id": vacancy.id,
                "source": vacancy.source,
                "external_id": vacancy.external_id,
                "name": vacancy.name,
                "description": vacancy.description,
                "url": vacancy.url,
                "employer_name": vacancy.employer_name,
                "area_name": vacancy.area_name,
                "salary_from": vacancy.salary_from,
                "salary_to": vacancy.salary_to,
                "salary_currency": vacancy.salary_currency,
                "salary_gross": vacancy.salary_gross,
                "experience": vacancy.experience,
                "employment": vacancy.employment,
                "schedule": vacancy.schedule,
                "published_at": vacancy.published_at,
                "is_open": vacancy.is_open,
            }
            for vacancy in vacancies
        ],
        "page": page,
        "per_page": per_page,
    }


@router.get("/sources")
def sources(_: User = Depends(get_current_user)):
    return {k: providers.NAMES[k] for k, enabled in providers.active().items() if enabled}


@router.get("/feed")
def get_feed(
    source: Literal["all","hh","trudvsem","superjob","habr","geekjob"] = "all",
    preference_id: int = Query(ge=1),
    salary_min: int | None = Query(default=None, ge=0),
    salary_max: int | None = Query(default=None, ge=0),
    page: int = Query(default=0, ge=0),
    per_page: int = Query(default=20, ge=1, le=50),
    radius_m: int = Query(default=1500, ge=100, le=5000),
    pages_per_batch: int = Query(default=1, ge=1, le=3),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает персональную порцию карточек вакансий."""

    preference = db.scalar(select(SearchPreference).where(
        SearchPreference.id == preference_id,
        SearchPreference.user_id == current_user.id,
        SearchPreference.is_active.is_(True),
    ))
    if preference is None:
        raise HTTPException(status_code=404, detail="Активный поисковый профиль не найден")

    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise HTTPException(status_code=422, detail="Минимальная зарплата больше максимальной")

    if source != "all" and not providers.active()[source]:
        raise HTTPException(422, "Площадка отключена. Выбери другой источник.")
    try:
        return build_feed(db, preference, salary_min, salary_max, page, per_page, pages_per_batch, radius_m, source)
    except HHServiceError as error:
        raise HTTPException(status_code=429 if error.retry_after else 502, headers={"Retry-After": str(error.retry_after)} if error.retry_after else None, detail=str(error)) from error


class VacancyDecision(BaseModel):
    ticket: str | None = Field(default=None, max_length=8192)
    position: int = Field(default=1, ge=1, le=350)
    decision: Literal["saved", "skipped"]


@router.put("/{vacancy_id}/decision")
def set_vacancy_decision(
    vacancy_id: int,
    data: VacancyDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Сохраняет действие пользователя с карточкой вакансии."""

    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None or vacancy.is_hidden:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")

    if data.ticket:
        try:
            payload = recommend.verify(data.ticket, current_user.id)
        except HTTPException:
            payload = None
        if payload and payload["vid"] == vacancy_id:
            recommend.track(db, payload, data.position, data.decision)

    query = select(UserVacancy).where(
        UserVacancy.user_id == current_user.id,
        UserVacancy.vacancy_id == vacancy_id,
    )
    record = db.scalar(query)
    if record is None:
        record = UserVacancy(
            user_id=current_user.id,
            vacancy_id=vacancy_id,
            decision=data.decision,
            status="saved" if data.decision == "saved" else None,
        )
        db.add(record)
    elif record.decision != data.decision:
        record.decision = data.decision
        record.status = "saved" if data.decision == "saved" else None

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Повтори действие с вакансией") from None

    return {"vacancy_id": vacancy_id, "decision": record.decision, "status": record.status}


FavoriteStatus = Literal[
    "saved", "planned", "applied", "waiting", "interview", "rejected", "offer"
]


class FavoriteUpdate(BaseModel):
    status: FavoriteStatus


def find_favorite(db: Session, user_id: int, vacancy_id: int):
    record = db.scalar(
        select(UserVacancy)
        .join(Vacancy, UserVacancy.vacancy_id == Vacancy.id)
        .where(
            UserVacancy.user_id == user_id,
            UserVacancy.vacancy_id == vacancy_id,
            UserVacancy.decision == "saved",
            Vacancy.is_hidden.is_(False),
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Вакансия не найдена в избранном")
    return record


@router.get("/favorites")
def get_favorites(
    decision: Literal["saved", "skipped"] = "saved",
    before: int | None = Query(default=None, gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает избранные или пропущенные вакансии текущего пользователя."""

    query = (
        select(UserVacancy, Vacancy)
        .join(Vacancy, UserVacancy.vacancy_id == Vacancy.id)
        .where(
            UserVacancy.user_id == current_user.id,
            UserVacancy.decision == decision,
            Vacancy.is_hidden.is_(False),
        )
        .order_by(UserVacancy.created_at.desc(), UserVacancy.id.desc())
    )
    skipped = decision == "skipped"
    if skipped:
        query = query.order_by(None).order_by(UserVacancy.id.desc()).limit(31)
        if before is not None:
            query = query.where(UserVacancy.id < before)
    rows = db.execute(query).all()
    result = {}
    if skipped:
        result["next_before"] = rows[29][0].id if len(rows) > 30 else None
        rows = rows[:30]
    return {**result, "items": [
        {
            "id": vacancy.id,
            "source": vacancy.source,
            "name": vacancy.name,
            "employer_name": vacancy.employer_name,
            "area_name": vacancy.area_name,
            "url": vacancy.url,
            "salary_from": vacancy.salary_from,
            "salary_to": vacancy.salary_to,
            "salary_currency": vacancy.salary_currency,
            "salary_gross": vacancy.salary_gross,
            "experience": vacancy.experience,
            "employment": vacancy.employment,
            "schedule": vacancy.schedule,
            "is_open": vacancy.is_open,
            "status": None if skipped else record.status or "saved",
            **({"description": vacancy.description} if skipped else {}),
            "saved_at": record.created_at,
            "updated_at": record.updated_at,
        }
        for record, vacancy in rows
    ]}


@router.patch("/favorites/{vacancy_id}")
def update_favorite(
    vacancy_id: int,
    data: FavoriteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Изменяет статус отклика без отправки отклика на HH."""

    record = find_favorite(db, current_user.id, vacancy_id)
    record.status = data.status
    db.commit()
    db.refresh(record)
    return {"vacancy_id": vacancy_id, "status": record.status}


@router.delete("/favorites/{vacancy_id}", status_code=204)
def delete_favorite(
    vacancy_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Убирает вакансию из избранного, сохраняя факт просмотра."""

    record = find_favorite(db, current_user.id, vacancy_id)
    record.decision = "skipped"
    record.status = None
    db.commit()


@router.get("/{vacancy_id}/details")
def vacancy_details(vacancy_id: int, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    return recommend.content(db, vacancy_id)


class Observation(BaseModel):
    ticket: str = Field(max_length=8192)
    position: int = Field(ge=1, le=350)
    event: Literal["shown", "details", "source_click"]


@router.post("/observe", status_code=204)
def observe(data: Observation, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    payload = recommend.verify(data.ticket, user.id)
    recommend.track(db, payload, data.position, data.event)
    db.commit()


class Refinement(BaseModel):
    ticket: str = Field(max_length=8192)


@router.post("/refine")
def refine(data: Refinement, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = user.id
    payload = recommend.verify(data.ticket, uid)
    if not payload["warm"]:
        raise HTTPException(422, "Повторная обработка не требуется")
    vid = payload["vid"]
    detail = recommend.content(db, vid, background=True)
    if detail["archived"]:
        return {"archived": True}
    if not detail["description"]:
        return {}
    pref = db.scalar(select(SearchPreference).where(
        SearchPreference.id == payload["pid"], SearchPreference.user_id == uid,
        SearchPreference.is_active.is_(True)))
    vacancy = db.get(Vacancy, vid)
    if not pref or not vacancy or vacancy.is_hidden:
        raise HTTPException(404, "Карточка недоступна")
    old = payload["features"]
    score, matched, features, summary = recommend.assess(
        old["criteria"], old["title"], pref, vacancy.name+"\n"+detail["description"], detail["skills"], True)
    info = semantic.compare(pref, {vid:(vacancy.name, semantic.document({},detail), True)})[vid]
    if info['reject']:
        return {'irrelevant': True}
    score = semantic.apply(features, info)
    return dict(match_score=score, matched_criteria=matched, skill_info=summary, refine=False,
                ticket=recommend.receipt(uid, pref.id, vid, payload["batch"], features, False))
