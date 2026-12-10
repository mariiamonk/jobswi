from app.core.config import settings
from app.services.email_service import send_password_reset_email


def test_password_reset_email_uses_frontend_reset_page(monkeypatch):
    sent_messages = []

    class FakeSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            pass

        def starttls(self, context=None):
            pass

        def login(self, username, password):
            pass

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_port", 587)
    monkeypatch.setattr(settings, "smtp_username", None)
    monkeypatch.setattr(settings, "smtp_password", None)
    monkeypatch.setattr(settings, "smtp_from_email", "noreply@example.com")
    monkeypatch.setattr(settings, "smtp_starttls", True)
    monkeypatch.setattr(
        settings,
        "frontend_base_url",
        "https://jobswi.example.com/",
    )
    monkeypatch.setattr(
        "app.services.email_service.smtplib.SMTP",
        FakeSMTP,
    )

    send_password_reset_email("person@example.com", "token+/value")

    assert len(sent_messages) == 1
    message = sent_messages[0]
    assert message["To"] == "person@example.com"
    assert message["Subject"] == "Восстановление пароля — Jobswi"
    assert (
        "https://jobswi.example.com/reset-password?token=token%2B%2Fvalue"
        in message.get_content()
    )
