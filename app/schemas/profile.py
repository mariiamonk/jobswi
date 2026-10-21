
from pydantic import BaseModel, ConfigDict, Field


class ProfileCreate(BaseModel):
    """Данные для создания профиля пользователя"""

    name: str = Field(min_length=1, max_length=100)


class ProfileResponse(BaseModel):
    """Данные профиля, которые возвращает API"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str | None



class ProfileUpdate(BaseModel):
    """Данные для изменения существующего профиля"""

    name: str | None = Field(default=None, min_length=1, max_length=100)
