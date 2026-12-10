import argparse
import sys

from sqlalchemy import select

from app.db.models import User
from app.db.session import SessionLocal


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Создать главного администратора JobSwi из существующего аккаунта."
    )
    parser.add_argument("email", help="Email уже зарегистрированного пользователя")
    args = parser.parse_args()

    email = args.email.strip().lower()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))

        if user is None:
            print("Пользователь с таким email не найден. Сначала зарегистрируйтесь.")
            return 1

        if not user.is_email_verified:
            print("Сначала подтвердите email этого пользователя.")
            return 1

        if not user.is_active:
            print("Нельзя назначить администратором заблокированный аккаунт.")
            return 1

        existing_superadmin = db.scalar(
            select(User).where(User.role == "superadmin")
        )
        if existing_superadmin is not None and existing_superadmin.id != user.id:
            print("Главный администратор уже назначен. Второго назначить нельзя.")
            return 1

        if user.role == "superadmin":
            print(f"{email} уже является главным администратором.")
            return 0

        user.role = "superadmin"
        db.commit()

    print(f"Пользователь {email} назначен главным администратором JobSwi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
