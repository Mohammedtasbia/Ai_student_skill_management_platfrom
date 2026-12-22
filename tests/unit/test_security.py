"""Unit tests for Argon2id password hashing and JWT access/refresh tokens."""

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_argon2_password_hashing():
    hashed = hash_password("StrongPass!2026")
    assert hashed != "StrongPass!2026"
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPass!2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_jwt_access_and_refresh_tokens():
    access = create_access_token("user-123", "student")
    refresh = create_refresh_token("user-123", "student")

    acc_payload = decode_token(access)
    ref_payload = decode_token(refresh)

    assert acc_payload["sub"] == "user-123"
    assert acc_payload["role"] == "student"
    assert acc_payload["type"] == "access"
    assert ref_payload["type"] == "refresh"
