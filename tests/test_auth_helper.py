from datetime import timedelta

import pytest
from jose import JWTError

from routers.auth.auth_helper import PasswordHasher, TokenManager


def test_password_hash_and_verify_roundtrip():
    hashed = PasswordHasher.hash_password("correct-horse")
    assert PasswordHasher.verify_password("correct-horse", hashed)


def test_password_verify_rejects_wrong_password():
    hashed = PasswordHasher.hash_password("correct-horse")
    assert not PasswordHasher.verify_password("wrong-password", hashed)


def test_create_and_decode_access_token_roundtrip():
    manager = TokenManager()
    token = manager.create_access_token({"id": 1, "sub": "a@b.com"})
    payload = manager.decode_access_token(token)
    assert payload["id"] == 1
    assert payload["type"] == "access"


def test_decode_expired_token_raises():
    manager = TokenManager()
    token = manager.create_access_token({"id": 1}, expires_delta=timedelta(seconds=-1))
    with pytest.raises(JWTError):
        manager.decode_access_token(token)
