
from pydantic import BaseModel, ConfigDict, Field, model_validator


class SearchPreferenceCreate(BaseModel):
    """Данные для создания настройки поиска вакансий"""

    position: str = Field(min_length=1, max_length=150)
    city_id: str | None = Field(default=None, max_length=50)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    experience: str | None = Field(default=None, max_length=30)
    work_format: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validate_salary_range(self):
        """Проверяет, что максимальная зарплата не меньше минимальной."""

        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError(
                "Максимальная зарплата не может быть меньше минимальной"
            )

        return self


class SearchPreferenceResponse(BaseModel):
    """Настройка поиска, возвращаемая API"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    position: str
    city_id: str | None
    salary_min: int | None
    salary_max: int | None
    experience: str | None
    work_format: str | None
    is_active: bool
