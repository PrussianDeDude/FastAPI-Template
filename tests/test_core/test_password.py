import uuid

from src.core.security.password import get_password_hash, verify_password


def test_hashed_password_is_verified() -> None:
    password = str(uuid.uuid4())

    password_hash = get_password_hash(password)
    assert verify_password(password, password_hash)


def test_invalid_password_is_not_verified() -> None:
    password = str(uuid.uuid4())
    password_hash = get_password_hash(password)

    assert not verify_password(str(uuid.uuid4()), password_hash)
