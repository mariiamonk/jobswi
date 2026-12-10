from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import get_current_admin, get_current_superadmin
from app.db.models import Profile, RefreshToken, SearchPreference, User, Vacancy
from app.db.session import get_db
from app.schemas.admin import (
    AdminDashboardResponse,
    AdminUserResponse,
    AdminUsersResponse,
    UserRoleUpdate,
    UserStatusUpdate,
)


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin"],
)


@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_admin_dashboard(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Возвращает основные показатели JobSwi для администратора."""

    return AdminDashboardResponse(
        total_users=db.scalar(select(func.count(User.id))) or 0,
        active_users=(
            db.scalar(
                select(func.count(User.id)).where(User.is_active.is_(True))
            )
            or 0
        ),
        blocked_users=(
            db.scalar(
                select(func.count(User.id)).where(User.is_active.is_(False))
            )
            or 0
        ),
        total_vacancies=db.scalar(select(func.count(Vacancy.id))) or 0,
        open_vacancies=(
            db.scalar(
                select(func.count(Vacancy.id)).where(Vacancy.is_open.is_(True))
            )
            or 0
        ),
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
    """Возвращает пользователей с поиском и постраничной навигацией."""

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

    user.is_active = data.is_active

    if not data.is_active:
        now = datetime.now(timezone.utc)
        active_tokens = db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()

        for token in active_tokens:
            token.revoked_at = now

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

    user.role = data.role
    db.commit()
    db.refresh(user)

    return AdminUserResponse.model_validate(user)
