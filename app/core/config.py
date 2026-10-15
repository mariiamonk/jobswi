
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    password_pepper: str

    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    hh_user_agent: str = "JobswiApp/1.0"
    hh_client_id: str
    hh_client_secret: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
