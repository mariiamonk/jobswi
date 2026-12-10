from datetime import datetime
from typing import Literal

from pydantic import AliasPath, BaseModel, ConfigDict, EmailStr, Field


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    name: str | None = Field(
        default=None,
        validation_alias=AliasPath("profile", "name"),
    )
    role: str
    is_email_verified: bool
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


class AdminUsersResponse(BaseModel):
    items: list[AdminUserResponse]
    total: int
    page: int
    per_page: int


class AdminDashboardResponse(BaseModel):
    total_users: int
    active_users: int
    blocked_users: int
    registrations_last_7_days: int
    users_logged_in_last_7_days: int
    total_vacancies: int
    open_vacancies: int
    closed_vacancies: int
    unknown_vacancies: int
    hidden_vacancies: int
    total_searches: int


class AdminVacancyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    external_id: str
    name: str
    url: str
    employer_name: str | None
    area_name: str | None
    salary_from: int | None
    salary_to: int | None
    salary_currency: str | None
    experience: str | None
    is_open: bool | None
    is_hidden: bool
    published_at: datetime | None
    fetched_at: datetime
    created_at: datetime


class AdminVacanciesResponse(BaseModel):
    items: list[AdminVacancyResponse]
    total: int
    page: int
    per_page: int


class AdminAuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_email: str
    actor_role: str
    action: str
    target_type: str
    target_id: str | None
    target_label: str | None
    created_at: datetime


class AdminAuditLogsResponse(BaseModel):
    items: list[AdminAuditLogResponse]
    total: int
    page: int
    per_page: int


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserRoleUpdate(BaseModel):
    role: Literal["user", "admin"]
