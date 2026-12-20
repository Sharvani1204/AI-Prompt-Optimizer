import os
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from database.repository import hash_password, verify_password


def test_pbkdf2_hashing_and_constant_time_verify():
    h1 = hash_password("secret123")
    h2 = hash_password("secret123")
    assert h1 != h2  # unique random salt per hash
    assert verify_password("secret123", h1) is True
    assert verify_password("wrongpass", h1) is False
    assert verify_password("secret123", "malformed-hash") is False
