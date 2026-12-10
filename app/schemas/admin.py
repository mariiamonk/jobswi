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


class AdminUsersResponse(BaseModel):
    items: list[AdminUserResponse]
    total: int
    page: int
    per_page: int


class AdminDashboardResponse(BaseModel):
    total_users: int
    active_users: int
    blocked_users: int
    total_vacancies: int
    open_vacancies: int
    total_searches: int


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserRoleUpdate(BaseModel):
    role: Literal["user", "admin"]
