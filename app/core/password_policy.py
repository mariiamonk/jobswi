"""Evaluate new passwords locally. Existing password hashes remain valid."""
import unicodedata

from fastapi import HTTPException
from zxcvbn import zxcvbn


def check_new_password(password: str, email: str, name: str = "") -> None:
    # Normalize for estimation only. The original password is hashed unchanged.
    sample = unicodedata.normalize("NFC", password).strip()
    # zxcvbn shares its custom dictionary across threads. Keep personal data out.
    personal = [email.split("@")[0], *name.split()]
    cleaned = sample.casefold().strip("0123456789!@#$%^&*()._-+ ")
    words = ["jobswi", "пароль", "йцукен", "фывапр", "привет", "админ",
             "секрет", "любовь", "password"]
    if (not 12 <= len(sample) <= 128
            or not any(c.isalpha() for c in sample)
            or any(cleaned == word.casefold() for word in personal)
            or len(set(sample.lower())) < 4
            or zxcvbn(sample, user_inputs=words, max_length=128)["score"] < 3):
        raise HTTPException(
            status_code=422,
            detail="Слишком простой пароль. Используй 12–128 символов с буквами. "
                   "Попробуй несколько несвязанных слов без имени и адреса почты.",
        )
