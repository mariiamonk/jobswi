from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.models import SearchPreference, User
from app.db.session import get_db
from app.schemas.search_preferences import (
    SearchPreferenceCreate,
    SearchPreferenceResponse,
)


router = APIRouter(
    prefix="/api/v1/search-preferences",
    tags=["Search preferences"],
)


@router.post(
    "",
    response_model=SearchPreferenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_search_preference(
    preference_data: SearchPreferenceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Создаёт настройку поиска для текущего пользователя."""

    preference = SearchPreference(
        user_id=current_user.id,
        position=preference_data.position,
        city_id=preference_data.city_id,
        salary_min=preference_data.salary_min,
        salary_max=preference_data.salary_max,
        experience=preference_data.experience,
        work_format=preference_data.work_format,
    )

    db.add(preference)
    db.commit()
    db.refresh(preference)

    return preference


@router.get(
    "",
    response_model=list[SearchPreferenceResponse],
)
def read_search_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Возвращает настройки поиска текущего пользователя."""

    statement = (
        select(SearchPreference)
        .where(SearchPreference.user_id == current_user.id)
        .order_by(SearchPreference.id)
    )

    return db.scalars(statement).all()
