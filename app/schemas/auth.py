from pydantic import (
    AliasPath,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class UserRegister(BaseModel):
    """Данные, необходимые для регистрации пользователя"""

    email: EmailStr
    name: str | None = Field(default=None, min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Имя не может состоять только из пробелов")

        return value

class UserLogin(BaseModel):
    """Данные, необходимые для входа пользователя"""

    email: EmailStr
    password: str = Field(max_length=128)

class TokenResponse(BaseModel):
    """Ответ сервера после успешного входа"""

    access_token: str
    token_type: str = "bearer"

class ResendVerificationRequest(BaseModel):
    """Email для повторной отправки письма."""

    email: EmailStr

class UserResponse(BaseModel):
    """Публичные данные пользователя"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    is_active: bool
    is_email_verified: bool
    name: str | None = Field(
        default=None,
        validation_alias=AliasPath("profile", "name"),
    )
