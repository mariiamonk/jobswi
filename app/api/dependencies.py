import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.models import User
from app.db.session import get_db


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Возвращает пользователя, определённого по JWT-токену"""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Необходим токен авторизации",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или просроченный токен",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Некорректный токен",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, int(user_id))

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Аккаунт заблокирован. Обратитесь к администратору.",
        )

    token_version = payload.get("ver", 0)
    if type(token_version) is not int or token_version != user.auth_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Сессия завершена. Войдите в аккаунт заново.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("sid"):
        from app.db.models import RefreshToken
        from sqlalchemy import select, func
        if db.scalar(select(RefreshToken.id).where(
            RefreshToken.user_id == user.id, RefreshToken.family_id == payload["sid"],
            RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > func.now()
        ).limit(1)) is None:
            raise HTTPException(401, "Сеанс завершён")
    return user


def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Проверяет, что текущий пользователь является администратором."""

    if current_user.role not in {"admin", "superadmin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для доступа к этому разделу",
        )

    return current_user


def get_current_superadmin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Проверяет, что текущий пользователь является главным администратором."""

    if current_user.role != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Изменять роли может только главный администратор",
        )

    return current_user
