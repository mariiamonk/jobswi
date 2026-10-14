
from pydantic_settings import BaseSettings, SettingsConfigDict

#BaseSettings — класс из pydantic-settings, который умеет загружать настройки из переменных окружения и файла .env, а также проверять их типы.
class Settings(BaseSettings):
    database_url: str
    secret_key: str
    password_pepper: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    hh_user_agent: str = "JobswiApp/1.0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
