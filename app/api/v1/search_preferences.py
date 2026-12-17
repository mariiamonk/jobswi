from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.models import SearchPreference, User
from app.db.session import get_db
from app.schemas.search_preferences import (
    SearchPreferenceCreate,
    SearchPreferenceResponse,
    SearchPreferenceUpdate,
)


router = APIRouter(
    prefix="/api/v1/search-preferences",
    tags=["Search preferences"],
)


def get_user_preference(
    preference_id: int,
    user_id: int,
    db: Session,
) -> SearchPreference:
    """Находит поисковый запрос, принадлежащий конкретному пользователю."""

    statement = select(SearchPreference).where(
        SearchPreference.id == preference_id,
        SearchPreference.user_id == user_id,
    )

    preference = db.scalar(statement)

    if preference is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Поисковый запрос не найден",
        )

    return preference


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
    """Создаёт поисковый запрос для текущего пользователя."""

    preference = SearchPreference(
        user_id=current_user.id,
        name=preference_data.name,
        position=preference_data.position.strip(),
        focus=preference_data.focus,
        city_id=preference_data.city_id,
        city_name=preference_data.city_name,
        positions=preference_data.positions,
        skills=preference_data.skills,
        metro_stations=preference_data.metro_stations,
        schedules=preference_data.schedules,
        employment_types=preference_data.employment_types,
        salary_min=preference_data.salary_min,
        salary_max=preference_data.salary_max,
        experience=preference_data.experience,
        work_format=preference_data.work_format,
        priority_order=preference_data.priority_order,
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
    """Возвращает поисковые запросы текущего пользователя."""

    statement = (
        select(SearchPreference)
        .where(SearchPreference.user_id == current_user.id)
        .order_by(SearchPreference.id)
    )

    return db.scalars(statement).all()


@router.patch(
    "/{preference_id}",
    response_model=SearchPreferenceResponse,
)
def update_search_preference(
    preference_id: int,
    preference_data: SearchPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Частично обновляет собственный поисковый запрос."""

    preference = get_user_preference(
        preference_id=preference_id,
        user_id=current_user.id,
        db=db,
    )

    update_data = preference_data.model_dump(exclude_unset=True)

    # Проверяем диапазон с учётом значений, которые уже находятся в БД.
    salary_min = update_data.get(
        "salary_min",
        preference.salary_min,
    )
    salary_max = update_data.get(
        "salary_max",
        preference.salary_max,
    )

    if (
        salary_min is not None
        and salary_max is not None
        and salary_max < salary_min
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Максимальная зарплата не может быть меньше минимальной"
            ),
        )

    if "position" in update_data:
        update_data["position"] = update_data["position"].strip()

    for field, value in update_data.items():
        setattr(preference, field, value)

    db.commit()
    db.refresh(preference)

    return preference


@router.delete(
    "/{preference_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_search_preference(
    preference_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Удаляет собственный поисковый запрос."""

    preference = get_user_preference(
        preference_id=preference_id,
        user_id=current_user.id,
        db=db,
    )

    db.delete(preference)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)