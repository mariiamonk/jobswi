from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal

PriorityCriterion = Literal[
    "metro",
    "skills",
    "salary",
    "experience",
    "work_format",
    "schedule",
    "employment",
]

class SearchPreferenceCreate(BaseModel):
    """Данные для создания поискового запроса."""

    name: str | None = Field(default=None, max_length=100)
    position: str = Field(min_length=1, max_length=150)

    city_id: str | None = Field(default=None, max_length=50)
    city_name: str | None = Field(default=None, max_length=150)

    focus: str | None = Field(default=None, max_length=400)
    positions: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    metro_stations: list[dict[str, object]] = Field(default_factory=list)
    schedules: list[str] = Field(default_factory=list)
    employment_types: list[str] = Field(default_factory=list)

    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    experience: str | None = Field(default=None, max_length=30)
    work_format: str | None = Field(default=None, max_length=30)

    priority_order: list[PriorityCriterion] = Field(
        default_factory=list,
        max_length=7,
    )

    @model_validator(mode="after")
    def validate_salary_range(self):
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError(
                "Максимальная зарплата не может быть меньше минимальной"
            )

        if len(self.priority_order) != len(set(self.priority_order)):
            raise ValueError("Критерии не должны повторяться")
        return self


class SearchPreferenceUpdate(BaseModel):
    """Поля, которые можно изменить в поисковом запросе."""

    name: str | None = Field(default=None, max_length=100)

    position: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    city_id: str | None = Field(default=None, max_length=50)
    city_name: str | None = Field(default=None, max_length=150)

    focus: str | None = Field(default=None, max_length=400)
    positions: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    metro_stations: list[dict[str, object]] = Field(default_factory=list)
    schedules: list[str] = Field(default_factory=list)
    employment_types: list[str] = Field(default_factory=list)

    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    experience: str | None = Field(default=None, max_length=30)
    work_format: str | None = Field(default=None, max_length=30)
    is_active: bool | None = None

    priority_order: list[PriorityCriterion] = Field(
        default_factory=list,
        max_length=7,
    )

    @model_validator(mode="after")
    def validate_fields(self):
        if "position" in self.model_fields_set:
            if self.position is None or not self.position.strip():
                raise ValueError(
                    "Название должности не может быть пустым"
                )

        if "is_active" in self.model_fields_set:
            if self.is_active is None:
                raise ValueError(
                    "Статус запроса не может быть пустым"
                )

        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError(
                "Максимальная зарплата не может быть меньше минимальной"
            )
        if len(self.priority_order) != len(set(self.priority_order)):
            raise ValueError("Критерии не должны повторяться")
        return self


class SearchPreferenceResponse(BaseModel):
    """Поисковый запрос, возвращаемый API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int

    name: str | None
    position: str

    city_id: str | None
    city_name: str | None

    focus: str | None = Field(default=None, max_length=400)
    positions: list[str]
    skills: list[str]
    metro_stations: list[dict[str, object]]
    schedules: list[str]
    employment_types: list[str]

    salary_min: int | None
    salary_max: int | None
    experience: str | None
    work_format: str | None

    is_active: bool
    priority_order: list[str]