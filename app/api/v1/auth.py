import logging
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import RedirectResponse
from app.core.password_policy import check_new_password
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.models import Profile, RefreshToken, User
from app.db.session import get_db
from app.schemas.auth import (
    ResendVerificationRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    PasswordResetRequest,
    PasswordResetConfirm,
)
from app.services.email_service import (
    EmailServiceError,
    send_verification_email,
    send_password_reset_email,
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Auth"],
)

logger = logging.getLogger(__name__)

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

    check_new_password(user_data.password, email, user_data.name or "")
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
    request: Request,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
):
    """Подтверждает адрес по одноразовому токену из письма"""

    browser = "text/html" in request.headers.get("accept", "").lower()

    def redirect(result: str):
        return RedirectResponse(
            "/login?verification=" + result,
            status_code=303,
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )

    if not 1 <= len(token) <= 256:
        if browser:
            return redirect("invalid")
        raise HTTPException(status_code=422, detail="Некорректная ссылка")

    token_hash = hash_token(token)

    user = db.scalar(
        select(User).where(
            User.email_verification_token_hash == token_hash
        )
    )

    if user is None:
        if browser:
            return redirect("invalid")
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
        if browser:
            return redirect("expired")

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

    if browser:
        return redirect("success")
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
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(user_data.email))
    )

    if user:
        user = db.scalar(select(User).where(User.id == user.id).with_for_update()
                         .execution_options(populate_existing=True))
    timestamp = int(datetime.now(timezone.utc).timestamp())
    if user and user.login_until > timestamp:
        raise HTTPException(429, "Вход временно ограничен. Повторите позже.",
                            headers={"Retry-After": str(user.login_until - timestamp)})
    if user and user.login_until:
        user.failed_logins = user.login_until = 0
    if user is None or not verify_password(
        user_data.password,
        user.password_hash,
    ):
        if user and user.is_active:
            user.failed_logins += 1
            if user.failed_logins >= 5:
                user.login_until = timestamp + 900
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Аккаунт заблокирован. Обратитесь к администратору.",
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Сначала подтвердите адрес электронной почты",
        )

    now = datetime.now(timezone.utc)
    user.failed_logins = user.login_until = 0
    family = secrets.token_hex(16)
    user.last_login_at = now
    refresh_token = create_refresh_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            family_id=family,
            expires_at=now + timedelta(
                days=settings.refresh_token_expire_days
            ),
        )
    )
    db.commit()

    response.set_cookie(
        key="jobswi_refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/api/v1/auth",
    )

    access_token = create_access_token(user.id, user.auth_version, family)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }

@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
)
def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    """Отправляет ссылку сброса пароля, не раскрывая наличие аккаунта."""

    generic_response = {
        "message": (
            "Если аккаунт с таким адресом существует, "
            "на него отправлена ссылка для восстановления пароля."
        )
    }

    user = db.scalar(
        select(User).where(User.email == str(request.email))
    )

    if user is None or not user.is_active:
        return generic_response

    token = secrets.token_urlsafe(32)
    user.password_reset_token_hash = hash_token(token)
    user.password_reset_expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=settings.password_reset_token_expire_minutes)
    )
    db.commit()

    try:
        send_password_reset_email(user.email, token)
    except EmailServiceError:
        # Не раскрываем, существует ли аккаунт, даже если SMTP недоступен.
        logger.exception("Не удалось отправить письмо для сброса пароля")

    return generic_response


@router.post("/password-reset/confirm")
def confirm_password_reset(
    reset_data: PasswordResetConfirm,
    response: Response,
    db: Session = Depends(get_db),
):
    """Устанавливает новый пароль и завершает все предыдущие сессии."""

    now = datetime.now(timezone.utc)
    token_hash = hash_token(reset_data.token)

    user = db.scalar(
        select(User)
        .where(User.password_reset_token_hash == token_hash)
        .with_for_update()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ссылка недействительна или срок её действия истёк.",
        )

    expires_at = user.password_reset_expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at is None or expires_at <= now:
        user.password_reset_token_hash = None
        user.password_reset_expires_at = None
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Ссылка недействительна или срок её действия истёк. "
                "Запросите восстановление пароля повторно."
            ),
        )

    check_new_password(reset_data.new_password, user.email, user.profile.name if user.profile and user.profile.name else "")
    user.failed_logins = user.login_until = 0
    user.password_hash = hash_password(reset_data.new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    user.auth_version += 1

    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    db.commit()

    response.delete_cookie(
        key="jobswi_refresh_token",
        path="/api/v1/auth",
        secure=settings.refresh_token_cookie_secure,
        httponly=True,
        samesite="lax",
    )

    return {
        "message": "Пароль успешно изменён. Теперь войдите с новым паролем."
    }


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refresh_access_token(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias="jobswi_refresh_token",
    ),
    db: Session = Depends(get_db),
):
    """Обновляет пару токенов по refresh cookie"""

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Отсутствует refresh token",
        )

    now = datetime.now(timezone.utc)
    token_hash = hash_token(refresh_token)

    stored_token = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )

    if stored_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный refresh token",
        )

    if stored_token.revoked_at is not None:
        active_tokens = db.scalars(
            select(RefreshToken).where(
                RefreshToken.family_id == stored_token.family_id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()

        for token_record in active_tokens:
            token_record.revoked_at = now

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token уже использован. Войдите заново.",
        )

    expires_at = stored_token.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        stored_token.revoked_at = now
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Срок действия refresh token истёк",
        )

    user = db.get(User, stored_token.user_id)

    if user is None or not user.is_email_verified or not user.is_active:
        stored_token.revoked_at = now
        db.commit()
        response.delete_cookie(
            key="jobswi_refresh_token",
            path="/api/v1/auth",
            secure=settings.refresh_token_cookie_secure,
            httponly=True,
            samesite="lax",
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не может обновить авторизацию",
        )

    stored_token.revoked_at = now
    new_refresh_token = create_refresh_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(new_refresh_token),
            family_id=stored_token.family_id,
            expires_at=now + timedelta(
                days=settings.refresh_token_expire_days
            ),
        )
    )

    db.commit()

    response.set_cookie(
        key="jobswi_refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/api/v1/auth",
    )

    return {
        "access_token": create_access_token(user.id, user.auth_version, stored_token.family_id),
        "token_type": "bearer",
    }

@router.post("/logout")
def logout_user(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias="jobswi_refresh_token",
    ),
    db: Session = Depends(get_db),
):
    """Завершает сессию, отзывая refresh token."""

    if refresh_token:
        token_record = db.scalar(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == hash_token(refresh_token)
            )
            .with_for_update()
        )

        if token_record is not None and token_record.revoked_at is None:
            token_record.revoked_at = datetime.now(timezone.utc)
            db.commit()

    response.delete_cookie(
        key="jobswi_refresh_token",
        path="/api/v1/auth",
        secure=settings.refresh_token_cookie_secure,
        httponly=True,
        samesite="lax",
    )

    return {"message": "Вы вышли из системы"}

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    """Возвращает профиль авторизованного пользователя"""
    return current_user

@router.get("/sessions")
def sessions(jobswi_refresh_token: str | None = Cookie(None),
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current = hash_token(jobswi_refresh_token) if jobswi_refresh_token else None
    rows = db.scalars(select(RefreshToken).where(
        RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None),
        RefreshToken.expires_at > datetime.now(timezone.utc)
    ).order_by(RefreshToken.created_at.desc()))
    return [dict(id=r.family_id, current=r.token_hash == current, expires=r.expires_at)
            for r in rows]


@router.delete("/sessions/{family}")
def end_session(family: str, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    rows = db.scalars(select(RefreshToken).where(
        RefreshToken.user_id == user.id, RefreshToken.family_id == family
    ).with_for_update()).all()
    if not rows:
        raise HTTPException(404, "Сеанс не найден")
    db.execute(update(RefreshToken).where(
        RefreshToken.user_id == user.id, RefreshToken.family_id == family,
        RefreshToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
    db.commit()
    return {"ok": True}
