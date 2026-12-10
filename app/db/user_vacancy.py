from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class UserVacancy(Base):
    """Решение пользователя по вакансии."""

    __tablename__ = 'user_vacancies'
    __table_args__ = (
        UniqueConstraint('user_id', 'vacancy_id', name='uq_user_vacancy'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'), index=True,
    )
    vacancy_id: Mapped[int] = mapped_column(
        ForeignKey('vacancies.id', ondelete='CASCADE'),
    )
    decision: Mapped[str] = mapped_column(String(20))
    status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )
