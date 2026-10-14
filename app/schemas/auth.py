from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    """Данные, необходимые для регистрации пользователя"""

    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

class UserLogin(BaseModel):
    """Данные, необходимые для входа пользователя"""

    email: EmailStr
    password: str = Field(max_length=128)

class TokenResponse(BaseModel):
    """Ответ сервера после успешного входа"""

    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    """Публичные данные пользователя"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
