from app.core.security import hash_password, verify_password


def test_hash_password_returns_argon2id_hash():
    password_hash = hash_password("test-password-123")

    assert password_hash.startswith("$argon2id$")


def test_verify_password_accepts_correct_password():
    password = "test-password-123"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_verify_password_rejects_wrong_password():
    password_hash = hash_password("test-password-123")

    assert verify_password("wrong-password", password_hash) is False


def test_verify_password_rejects_invalid_hash():
    assert verify_password("test-password-123", "not-a-valid-hash") is False