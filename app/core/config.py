
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    password_pepper: str

    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    refresh_token_cookie_secure: bool = False

    trudvsem_record_offset: bool = False
    trudvsem_enabled: bool = True
    habr_enabled: bool = False
    geekjob_enabled: bool = False
    superjob_key: str = ""
    provider_timeout: float = 4.0
    trudvsem_timeout: float = 20.0

    hh_user_agent: str = "JobswiApp/1.0"
    hh_client_id: str
    hh_client_secret: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    email_verification_token_expire_minutes: int = 30
    password_reset_token_expire_minutes: int = 30
    frontend_base_url: str = "http://localhost:5173"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_starttls: bool = True

    app_base_url: str = "http://localhost:8000"


settings = Settings()
