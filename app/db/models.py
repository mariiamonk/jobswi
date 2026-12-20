from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    """Базовый класс для моделей SQLAlchemy."""


class User(Base):
    __tablename__ = "users"
    failed_logins: Mapped[int] = mapped_column(Integer, server_default="0")
    login_until: Mapped[int] = mapped_column(Integer, server_default="0")

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )

    is_email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    email_verification_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    email_verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    password_reset_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        unique=True,
        index=True,
    )

    password_reset_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    auth_version: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        String(20),
        default="user",
        server_default=text("'user'"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    profile: Mapped["Profile | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    search_preferences: Mapped[list["SearchPreference"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
    )
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")

json_type = JSON().with_variant(JSONB(), "postgresql")
class SearchPreference(Base):
    """Сохранённый поисковый запрос пользователя."""

    __tablename__ = "search_preferences"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    position: Mapped[str] = mapped_column(String(150))
    focus: Mapped[str | None] = mapped_column(String(400))

    city_id: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    city_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    positions: Mapped[list[str]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    skills: Mapped[list[str]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    metro_stations: Mapped[list[dict[str, object]]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    schedules: Mapped[list[str]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    employment_types: Mapped[list[str]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    priority_order: Mapped[list[str]] = mapped_column(
        json_type,
        default=list,
        server_default=text("'[]'"),
        nullable=False,
    )
    salary_min: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    salary_max: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    experience: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    work_format: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        back_populates="search_preferences",
    )

class Vacancy(Base):

    __tablename__ = "vacancies"

    __table_args__ = (
        UniqueConstraint(
            "source",
            "external_id",
            name="uq_vacancies_source_external_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    source: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    external_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    url: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    employer_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    area_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    salary_from: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    salary_to: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    salary_currency: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
    salary_gross: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    experience: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    employment: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    schedule: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    is_open: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )
    is_hidden: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

class RefreshToken(Base):
    """Refresh-токен пользователя для обновления авторизации."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    family_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )



class AdminAuditLog(Base):
    """Неизменяемая запись о действии администратора."""

    __tablename__ = "admin_audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_email: Mapped[str] = mapped_column(String(255), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(20), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )


class JobContent(Base):
    __tablename__ = "job_content"
    vacancy_id: Mapped[int] = mapped_column(ForeignKey("vacancies.id", ondelete="CASCADE"), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    fetched: Mapped[int] = mapped_column(Integer)


class Exposure(Base):
    __tablename__ = "rank_exposures"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vacancy_id: Mapped[int] = mapped_column(ForeignKey("vacancies.id", ondelete="CASCADE"))
    profile_id: Mapped[int] = mapped_column(ForeignKey("search_preferences.id", ondelete="CASCADE"))
    batch: Mapped[str] = mapped_column(String(32))
    position: Mapped[int] = mapped_column(Integer)
    features: Mapped[dict] = mapped_column(JSON)
    shown: Mapped[int] = mapped_column(Integer, index=True)
    details: Mapped[int | None] = mapped_column(Integer)
    source_click: Mapped[int | None] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String(8))
    decided: Mapped[int | None] = mapped_column(Integer)


class FeedRun(Base):
    """One aggregate per requested source, no identity, title or query."""
    __tablename__ = 'feed_runs'
    id: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[int] = mapped_column(Integer, index=True)
    source: Mapped[str] = mapped_column(String(30))
    scanned: Mapped[int] = mapped_column(Integer)
    returned: Mapped[int] = mapped_column(Integer)
    elapsed_ms: Mapped[int] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(String(40))
    excluded: Mapped[dict] = mapped_column(JSON)
