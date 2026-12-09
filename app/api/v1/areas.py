from fastapi import APIRouter, HTTPException, Query

from app.services.hh_service import (
    HHServiceError,
    search_cities,
)


router = APIRouter(
    prefix="/api/v1/areas",
    tags=["Areas"],
)


@router.get("/cities")
def get_cities(
    text: str = Query(min_length=2, max_length=100),
):
    """Ищет города по названию."""

    try:
        return search_cities(text)

    except HHServiceError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error