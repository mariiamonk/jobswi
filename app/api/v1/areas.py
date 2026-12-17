from fastapi import APIRouter, HTTPException, Query
from fastapi import APIRouter, HTTPException, Path, Query

from app.services.hh_service import (
    HHServiceError,
    search_cities,
    get_metro_stations,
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

@router.get("/metro/{city_id}")
def get_metro(
    city_id: str = Path(pattern=r"^[0-9]+$"),
):
    """Возвращает станции метро выбранного города."""

    try:
        return [
            {key: value for key, value in station.items() if key not in {"lat", "lng"}}
            for station in get_metro_stations(city_id)
        ]

    except HHServiceError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error