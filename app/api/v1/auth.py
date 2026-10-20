import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.models import Profile, User
from app.db.session import get_db
from app.schemas.auth import (
    ResendVerificationRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.email_service import (
    EmailServiceError,
    send_verification_email,
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Auth"],
)

def prepare_verification_token(user: User) -> str:
    """Создаёт одноразовый токен подтверждения email"""

    token = secrets.token_urlsafe(32)

    user.email_verification_token_hash = hash_token(token)
    user.email_verification_expires_at = (
        datetime.now(timezone.utc)
        + timedelta(
            minutes=settings.email_verification_token_expire_minutes
        )
    )

    return token


def send_verification_or_raise(user: User, token: str) -> None:
    """Отправляет письмо и преобразует ошибку SMTP в HTTP"""

    try:
        send_verification_email(user.email, token)
    except EmailServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Не удалось отправить письмо. "
                "Попробуйте запросить повторную отправку."
            ),
        ) from None

@router.get("/health")
def auth_health_check():
    return {"message": "Auth router is working!"}


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    email = str(user_data.email)

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован",
        )

    user = User(
        email=email,
        password_hash=hash_password(user_data.password),
        is_email_verified=False,
    )

    if user_data.name is not None:
        user.profile = Profile(name=user_data.name)

    verification_token = prepare_verification_token(user)

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован",
        ) from None

    send_verification_or_raise(user, verification_token)

    return user

@router.get("/verify-email")
def verify_email(
    token: str = Query(min_length=1, max_length=256),
    db: Session = Depends(get_db),
):
    """Подтверждает адрес по одноразовому токену из письма"""

    token_hash = hash_token(token)

    user = db.scalar(
        select(User).where(
            User.email_verification_token_hash == token_hash
        )
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ссылка недействительна или уже использована",
        )

    expires_at = user.email_verification_expires_at

    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at is None or expires_at <= datetime.now(timezone.utc):
        user.email_verification_token_hash = None
        user.email_verification_expires_at = None
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Срок действия ссылки истёк. "
                "Запросите письмо повторно."
            ),
        )

    user.is_email_verified = True
    user.email_verification_token_hash = None
    user.email_verification_expires_at = None

    db.commit()

    return {
        "message": "Email подтверждён. Теперь можно войти в аккаунт."
    }


@router.post("/resend-verification")
def resend_verification_email(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db),
):
    """Повторно отправляет письмо неподтверждённому пользователю"""

    user = db.scalar(
        select(User).where(User.email == str(request.email))
    )

    generic_message = {
        "message": (
            "Если аккаунт существует и email ещё не подтверждён, "
            "будет отправлено письмо."
        )
    }

    if user is None or user.is_email_verified:
        return generic_message

    verification_token = prepare_verification_token(user)
    db.commit()

    send_verification_or_raise(user, verification_token)

    return generic_message



@router.post(
    "/login",
    response_model=TokenResponse,
)
def login_user(
    user_data: UserLogin,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(user_data.email))
    )

    if user is None or not verify_password(
        user_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Сначала подтвердите адрес электронной почты",
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    """Возвращает профиль авторизованного пользователя"""
    return current_user