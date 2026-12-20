from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import get_current_admin, get_current_superadmin
from app.db.models import (
    AdminAuditLog,
    Profile,
    RefreshToken,
    SearchPreference,
    User,
    Vacancy,
)
from app.db.session import get_db
from app.schemas.admin import (
    AdminAuditLogResponse,
    AdminAuditLogsResponse,
    AdminDashboardResponse,
    AdminUserResponse,
    AdminUsersResponse,
    AdminVacanciesResponse,
    AdminVacancyResponse,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.providers import verify_listing
from app.services.hh_service import HHServiceError, get_vacancy
from app.services.vacancy_service import save_vacancies


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin"],
)


def add_audit_log(
    db: Session,
    actor: User,
    action: str,
    target_type: str,
    target_id: int | str | None,
    target_label: str | None,
) -> None:
    """Добавляет запись об административном действии."""

    db.add(
        AdminAuditLog(
            actor_id=actor.id,
            actor_email=actor.email,
            actor_role=actor.role,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            target_label=target_label[:255] if target_label else None,
        )
    )


@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_admin_dashboard(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Возвращает агрегированную статистику без раскрытия поисковых запросов."""

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    return AdminDashboardResponse(
        total_users=db.scalar(select(func.count(User.id))) or 0,
        active_users=db.scalar(
            select(func.count(User.id)).where(User.is_active.is_(True))
        ) or 0,
        blocked_users=db.scalar(
            select(func.count(User.id)).where(User.is_active.is_(False))
        ) or 0,
        registrations_last_7_days=db.scalar(
            select(func.count(User.id)).where(User.created_at >= week_ago)
        ) or 0,
        users_logged_in_last_7_days=db.scalar(
            select(func.count(User.id)).where(User.last_login_at >= week_ago)
        ) or 0,
        total_vacancies=db.scalar(select(func.count(Vacancy.id))) or 0,
        open_vacancies=db.scalar(
            select(func.count(Vacancy.id)).where(
                Vacancy.is_open.is_(True),
                Vacancy.is_hidden.is_(False),
            )
        ) or 0,
        closed_vacancies=db.scalar(
            select(func.count(Vacancy.id)).where(
                Vacancy.is_hidden.is_(False),
                Vacancy.is_open.is_(False),
            )
        ) or 0,
        unknown_vacancies=db.scalar(
            select(func.count(Vacancy.id)).where(
                Vacancy.is_hidden.is_(False),
                Vacancy.is_open.is_(None),
            )
        ) or 0,
        hidden_vacancies=db.scalar(
            select(func.count(Vacancy.id)).where(Vacancy.is_hidden.is_(True))
        ) or 0,
        # Только общее количество. Содержимое профилей и запросов не выдаётся.
        total_searches=db.scalar(select(func.count(SearchPreference.id))) or 0,
    )


@router.get("/users", response_model=AdminUsersResponse)
def get_admin_users(
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Возвращает пользователей без их поисковых профилей и истории запросов."""

    statement = select(User).options(selectinload(User.profile))
    count_statement = select(func.count(User.id)).select_from(User)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        search_filter = or_(
            User.email.ilike(pattern),
            Profile.name.ilike(pattern),
        )
        statement = statement.outerjoin(Profile).where(search_filter)
        count_statement = count_statement.outerjoin(Profile).where(search_filter)

    total = db.scalar(count_statement) or 0
    users = db.scalars(
        statement
        .order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).all()

    return AdminUsersResponse(
        items=[AdminUserResponse.model_validate(user) for user in users],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserResponse,
)
def update_user_status(
    user_id: int,
    data: UserStatusUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Блокирует или разблокирует обычный пользовательский аккаунт."""

    user = db.scalar(
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user_id)
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if not data.is_active and user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя заблокировать собственный аккаунт",
        )

    if not data.is_active and user.role in {"admin", "superadmin"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя заблокировать аккаунт администратора",
        )

    changed = user.is_active != data.is_active
    user.is_active = data.is_active

    if changed and not data.is_active:
        user.auth_version += 1
        now = datetime.now(timezone.utc)
        active_tokens = db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()

        for token in active_tokens:
            token.revoked_at = now

    if changed:
        add_audit_log(
            db,
            current_admin,
            "user_unblocked" if data.is_active else "user_blocked",
            "user",
            user.id,
            user.email,
        )

    db.commit()
    db.refresh(user)

    return AdminUserResponse.model_validate(user)


@router.patch(
    "/users/{user_id}/role",
    response_model=AdminUserResponse,
)
def update_user_role(
    user_id: int,
    data: UserRoleUpdate,
    current_superadmin: User = Depends(get_current_superadmin),
    db: Session = Depends(get_db),
):
    """Назначает или снимает права администратора."""

    user = db.scalar(
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user_id)
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if user.id == current_superadmin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя изменять собственную роль",
        )

    if user.role == "superadmin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя изменять роль главного администратора",
        )

    if data.role == "admin" and not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сначала разблокируйте аккаунт пользователя",
        )

    old_role = user.role
    user.role = data.role
    if old_role != data.role:
        add_audit_log(
            db,
            current_superadmin,
            "admin_promoted" if data.role == "admin" else "admin_demoted",
            "user",
            user.id,
            user.email,
        )

    db.commit()
    db.refresh(user)

    return AdminUserResponse.model_validate(user)


@router.get("/vacancies", response_model=AdminVacanciesResponse)
def get_admin_vacancies(
    source: Literal["hh","trudvsem","superjob","habr","geekjob"] | None = None,
    q: str | None = Query(default=None, max_length=160),
    status_filter: Literal["all", "open", "closed", "unknown", "hidden"] = Query(
        default="all",
        alias="status",
    ),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Возвращает вакансии и последнее известное состояние их актуальности."""

    statement = select(Vacancy)
    if source:
        statement = statement.where(Vacancy.source == source)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Vacancy.name.ilike(pattern),
                Vacancy.employer_name.ilike(pattern),
                Vacancy.area_name.ilike(pattern),
                Vacancy.external_id.ilike(pattern),
            )
        )

    if status_filter == "hidden":
        statement = statement.where(Vacancy.is_hidden.is_(True))
    elif status_filter == "open":
        statement = statement.where(
            Vacancy.is_hidden.is_(False),
            Vacancy.is_open.is_(True),
        )
    elif status_filter == "closed":
        statement = statement.where(
            Vacancy.is_hidden.is_(False),
            Vacancy.is_open.is_(False),
        )
    elif status_filter == "unknown":
        statement = statement.where(
            Vacancy.is_hidden.is_(False),
            Vacancy.is_open.is_(None),
        )

    count_statement = select(func.count()).select_from(statement.subquery())
    total = db.scalar(count_statement) or 0
    vacancies = db.scalars(
        statement
        .order_by(Vacancy.fetched_at.desc(), Vacancy.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).all()

    return AdminVacanciesResponse(
        items=[AdminVacancyResponse.model_validate(item) for item in vacancies],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post(
    "/vacancies/{vacancy_id}/check",
    response_model=AdminVacancyResponse,
)
def check_admin_vacancy(
    vacancy_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Проверяет состояние вакансии непосредственно на исходной площадке."""

    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")
    try:
        if vacancy.source == "hh":
            fresh_vacancy = get_vacancy(vacancy.external_id)
        else:
            fresh_vacancy = verify_listing(vacancy.source,vacancy.external_id,vacancy.url)
            fresh_vacancy['area'] = {'name':vacancy.area_name or fresh_vacancy['area']['name']}
    except HHServiceError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    if fresh_vacancy is None:
        vacancy.is_open = False
        vacancy.fetched_at = datetime.now(timezone.utc)
        status_label = "Закрыта или удалена на HeadHunter"
    else:
        save_vacancies(db, [fresh_vacancy],source=vacancy.source)
        vacancy = db.get(Vacancy, vacancy_id)
        status_label = (
            "Актуальна" if vacancy.is_open is True
            else "Закрыта" if vacancy.is_open is False
            else "Не удалось определить"
        )

    add_audit_log(
        db,
        current_admin,
        "vacancy_checked",
        "vacancy",
        vacancy.id,
        f"{vacancy.name}: {status_label}",
    )
    db.commit()
    db.refresh(vacancy)
    return AdminVacancyResponse.model_validate(vacancy)


@router.delete(
    "/vacancies/{vacancy_id}",
    response_model=AdminVacancyResponse,
)
def hide_admin_vacancy(
    vacancy_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Скрывает вакансию из пользовательской выдачи без потери истории."""

    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")

    if not vacancy.is_hidden:
        vacancy.is_hidden = True
        add_audit_log(
            db,
            current_admin,
            "vacancy_hidden",
            "vacancy",
            vacancy.id,
            vacancy.name,
        )

    db.commit()
    db.refresh(vacancy)
    return AdminVacancyResponse.model_validate(vacancy)


@router.post(
    "/vacancies/{vacancy_id}/restore",
    response_model=AdminVacancyResponse,
)
def restore_admin_vacancy(
    vacancy_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Возвращает ранее скрытую вакансию в пользовательскую выдачу."""

    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Вакансия не найдена")

    if vacancy.is_hidden:
        vacancy.is_hidden = False
        add_audit_log(
            db,
            current_admin,
            "vacancy_restored",
            "vacancy",
            vacancy.id,
            vacancy.name,
        )

    db.commit()
    db.refresh(vacancy)
    return AdminVacancyResponse.model_validate(vacancy)


@router.get("/audit-logs", response_model=AdminAuditLogsResponse)
def get_admin_audit_logs(
    q: str | None = Query(None,max_length=160),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Показывает журнал действий администраторов и суперадминистратора."""

    statement = select(AdminAuditLog)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        statement = statement.where(or_(AdminAuditLog.actor_email.ilike(pattern),
                                        AdminAuditLog.target_label.ilike(pattern),
                                        AdminAuditLog.action.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    logs = db.scalars(
        statement
        .order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).all()

    return AdminAuditLogsResponse(
        items=[AdminAuditLogResponse.model_validate(item) for item in logs],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/ranking")
def ranking_stats(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    import time
    from app.db.models import Exposure as E
    stats = db.execute(select(
        func.count(E.id), func.count(E.details), func.count(E.source_click),
        func.count(E.id).filter(E.outcome == 'saved'),
        func.count(E.id).filter(E.outcome == 'skipped'),
        func.count(func.distinct(E.user_id))
    ).where(E.shown >= int(time.time()) - 7*86400)).one()
    return dict(zip(('shown','details','clicks','saved','skipped','users'), stats))


@router.get('/analytics')
def analytics(days: int = Query(7,ge=1,le=90), _: User = Depends(get_current_admin),
              db: Session = Depends(get_db)):
    """Actual impressions, source batches and database inventory are distinct."""
    import time
    from collections import Counter
    from app.db.models import Exposure as E, FeedRun as R
    from app.services.providers import NAMES, active

    start = int(time.time()) - days*86400
    sources = []
    for src, enabled in active().items():
        funnel = db.execute(select(
            func.count(E.id).label('shown'),func.count(E.details).label('details'),
            func.count(E.source_click).label('clicks'),
            func.count(E.id).filter(E.outcome=='saved').label('saved'),
            func.count(E.id).filter(E.outcome=='skipped').label('skipped'),
            func.count(func.distinct(E.user_id)).label('users')
        ).select_from(E).join(Vacancy,E.vacancy_id==Vacancy.id)
          .where(Vacancy.source==src,E.shown>=start)).mappings().one()
        batches = db.execute(select(
            func.count(R.id).label('runs'),func.count(R.error).label('errors'),
            func.coalesce(func.sum(R.scanned),0).label('scanned'),
            func.coalesce(func.sum(R.returned),0).label('returned'),
            func.avg(R.elapsed_ms).label('avg_ms'),func.max(R.created).label('last')
        ).where(R.source==src,R.created>=start)).mappings().one()
        excluded = Counter()
        for row in db.scalars(select(R.excluded).where(R.source==src,R.created>=start)
                              .execution_options(yield_per=500)):
            excluded.update(row)
        last_error = db.execute(select(R.created,R.error).where(
            R.source==src,R.created>=start,R.error.is_not(None)).order_by(R.id.desc()).limit(1)).first()
        inventory = db.scalar(select(func.count(Vacancy.id)).where(
            Vacancy.source==src,Vacancy.is_hidden.is_(False),Vacancy.is_open.is_(True)))
        sources.append(dict(source=src,name=NAMES[src],enabled=enabled,inventory=inventory,
                            **funnel,**batches,excluded=dict(excluded),
                            last_error=list(last_error) if last_error else None))
    users = db.scalar(select(func.count(func.distinct(E.user_id))).where(E.shown>=start))
    return dict(days=days,users=users,sources=sources)


@router.post('/training-export')
def export_training(days: int = Query(7,ge=1,le=90),
                    admin: User = Depends(get_current_superadmin),db: Session = Depends(get_db)):
    """Export a bounded sample. Group within a feed, without stable user identifiers."""
    import time
    from fastapi.responses import JSONResponse
    from app.db.models import Exposure as E

    query = select(E,Vacancy.source).join(Vacancy,E.vacancy_id==Vacancy.id).where(
        E.shown>=int(time.time())-days*86400).order_by(E.shown.desc(),E.id).limit(5001)
    records = db.execute(query).all()
    rows = []
    for e,src in records[:5000]:
        f = e.features
        semantic = f.get('semantic') or {}
        rows.append(dict(group=e.batch,source=src,position=e.position,day_utc=e.shown//86400,
            version=f.get('version'),score=f.get('score'),title_score=f.get('title'),
            full=f.get('full'),interest=f.get('interest'),coverage=f.get('coverage'),
            criteria={k:v for k,v in (f.get('criteria') or {}).items() if isinstance(v,(int,float))},
            similarity={k:semantic.get(k) for k in ('mode','role','affinity','relevance','overlap')},
            details=e.details is not None,click=e.source_click is not None,outcome=e.outcome))
    add_audit_log(db,admin,'training_export','analytics',None,f'Дней: {days}, строк: {len(rows)}')
    db.commit()
    return JSONResponse({'rows':rows,'truncated':len(records)>5000},headers={'Cache-Control':'no-store'})


@router.post("/users/{uid}/unlock")
def clear_login_limit(uid: int, admin: User = Depends(get_current_admin),
                      db: Session = Depends(get_db)):
    u = db.get(User, uid, with_for_update=True)
    if not u or (u.role != "user" and admin.role != "superadmin"):
        raise HTTPException(403, "Недоступно")
    u.failed_logins = u.login_until = 0
    add_audit_log(db, admin, "login_unlocked", "user", uid, None)
    db.commit()
    return {"ok": True}


@router.delete("/users/{uid}/purge")
def purge_account(uid: int, admin: User = Depends(get_current_superadmin),
                  db: Session = Depends(get_db)):
    from sqlalchemy import delete
    u = db.get(User, uid, with_for_update=True)
    if not u or u.role != "user" or uid == admin.id:
        raise HTTPException(403, "Удалять можно только обычных пользователей")
    add_audit_log(db, admin, "account_deleted", "user", uid, None)
    db.execute(delete(User).where(User.id == uid))
    db.commit()
    return {"ok": True}


@router.delete("/vacancies/{vid}/purge")
def purge_listing(vid: int, admin: User = Depends(get_current_superadmin),
                  db: Session = Depends(get_db)):
    from sqlalchemy import delete
    v = db.get(Vacancy, vid, with_for_update=True)
    if not v or not v.is_hidden:
        raise HTTPException(409, "Сначала скройте вакансию")
    add_audit_log(db, admin, "vacancy_deleted", "vacancy", vid, v.source)
    db.execute(delete(Vacancy).where(Vacancy.id == vid))
    db.commit()
    return {"ok": True}


@router.get("/diagnostics")
def diagnostics(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    from app.services.providers import active
    from app.db.models import FeedRun
    import time
    checks = db.scalars(select(AdminAuditLog).where(
        AdminAuditLog.target_type == "provider").order_by(AdminAuditLog.id.desc()).limit(100))
    logs = [dict(source=x.target_id, at=x.created_at, result=x.target_label) for x in checks]
    locks = db.scalars(select(User).where(User.login_until > int(time.time())))
    blocked = [dict(id=x.id, email=x.email, until=x.login_until) for x in locks
               if x.role == 'user' or admin.role == 'superadmin']
    rows = db.scalars(select(FeedRun).order_by(FeedRun.id.desc()).limit(100))
    return dict(enabled=active(), logs=logs, blocked=blocked, batches=[
        dict(source=r.source, at=r.created, error=r.error, scanned=r.scanned,
             returned=r.returned, excluded=r.excluded) for r in rows])


@router.post("/diagnostics/{source}")
def probe_source(source: str, admin: User = Depends(get_current_admin),
                 db: Session = Depends(get_db)):
    import time
    import httpx
    from app.services import providers, hh_service
    if not providers.active().get(source):
        raise HTTPException(404, "Источник отключён")
    last = db.scalar(select(AdminAuditLog).where(
        AdminAuditLog.target_type == "provider", AdminAuditLog.target_id == source,
        AdminAuditLog.created_at > datetime.now(timezone.utc) - timedelta(seconds=30)))
    if last:
        raise HTTPException(429, "Повторите через 30 секунд")
    start = time.monotonic()
    try:
        if source == "hh":
            result = hh_service.search_vacancies(text="продавец", area=1, page=0, per_page=5)
        elif source == "geekjob":
            result = {"items": providers.it_sources.geekjob(providers.timeout_for(source), fresh=True)[:5]}
        else:
            term = {"geekjob": "", "habr": "Python"}.get(source, "продавец")
            result = providers.download(source, term, "", 0, 5)
        label = f"Ответ получен, карточек: {len(result['items'])}"
    except Exception as exc:
        root = exc.__cause__ or exc
        if isinstance(root, httpx.HTTPStatusError):
            label = f"HTTP {root.response.status_code}"
        elif isinstance(exc, HHServiceError) and "403" in str(exc):
            label = "Пауза после HTTP 403"
        else:
            label = type(root).__name__
    label += f" ({time.monotonic()-start:.2f} с)"
    add_audit_log(db, admin, "source_check", "provider", source, label)
    db.commit()
    return {"result": label}
