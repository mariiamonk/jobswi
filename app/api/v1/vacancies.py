from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.hh_service import (
    HHServiceError,
    search_vacancies,
)
from app.services.vacancy_service import save_vacancies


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

        return result

    except HHServiceError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error