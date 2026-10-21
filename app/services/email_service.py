import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import settings


class EmailServiceError(Exception):
    """Ошибка при отправке электронного письма."""


def send_verification_email(to_email: str, token: str) -> None:
    """Отправляет пользователю ссылку для подтверждения email."""

    if not settings.smtp_host or not settings.smtp_from_email:
        raise EmailServiceError(
            "Почтовый сервер не настроен. Проверьте настройки SMTP."
        )

    if bool(settings.smtp_username) != bool(settings.smtp_password):
        raise EmailServiceError(
            "Для SMTP необходимо настроить и логин, и пароль."
        )

    verification_url = (
        f"{settings.app_base_url.rstrip('/')}"
        f"/api/v1/auth/verify-email?token={quote(token, safe='')}"
    )

    message = EmailMessage()
    message["Subject"] = "Подтверждение электронной почты — Jobswi"
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message.set_content(
        "Здравствуйте!\n\n"
        "Чтобы подтвердить адрес электронной почты для Jobswi, "
        "откройте ссылку:\n\n"
        f"{verification_url}\n\n"
        "Если вы не регистрировались в Jobswi, проигнорируйте это письмо."
    )

    try:
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=20,
        ) as server:
            server.ehlo()

            if settings.smtp_starttls:
                server.starttls(context=ssl.create_default_context())
                server.ehlo()

            if settings.smtp_username:
                server.login(
                    settings.smtp_username,
                    settings.smtp_password,
                )

            server.send_message(message)

    except (OSError, smtplib.SMTPException) as error:
        raise EmailServiceError(
            "Не удалось отправить письмо для подтверждения email."
        ) from error