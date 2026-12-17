from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.db.models import Vacancy


def parse_datetime(value: str | None) -> datetime | None:
    """Преобразует дату из ответа HeadHunter в datetime"""

    if not value:
        return None

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def save_vacancies(
    db: Session,
    items: list[dict],
    *, source: str = "hh",
) -> int:
    """Сохраняет вакансии одного источника или обновляет существующие"""

    saved_count = 0

    try:
        for item in items:
            external_id = item.get("id")
            name = item.get("name")
            url = item.get("alternate_url") or item.get("url")

            if not external_id or not name or not url:
                continue

            salary = item.get("salary") or {}
            employer = item.get("employer") or {}
            area = item.get("area") or {}
            experience = item.get("experience") or {}
            employment = item.get("employment") or {}
            schedule = item.get("schedule") or {}

            values = {
                "name": name,
                "description": item.get("description"),
                "url": url,
                "employer_name": employer.get("name"),
                "area_name": area.get("name"),
                "salary_from": salary.get("from"),
                "salary_to": salary.get("to"),
                "salary_currency": salary.get("currency"),
                "salary_gross": salary.get("gross"),
                "experience": experience.get("name"),
                "employment": employment.get("name"),
                "schedule": schedule.get("name"),
                "published_at": parse_datetime(
                    item.get("published_at")
                ),
                "fetched_at": datetime.now(timezone.utc),
                "is_open": not item.get("archived", False),
            }

            insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
            statement = insert(Vacancy).values(source=source, external_id=str(external_id), **values)
            # Never reset the administrator's visibility flags during refresh.
            db.execute(statement.on_conflict_do_update(
                index_elements=[Vacancy.source, Vacancy.external_id], set_=values))
            saved_count += 1
        db.commit()

    except Exception:
        db.rollback()
        raise

    return saved_count
