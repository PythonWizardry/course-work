from datetime import timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models import User, UserRole

# --- passwords ---


def test_hash_is_not_the_plain_password() -> None:
    assert hash_password("secret123") != "secret123"


def test_verify_password_accepts_correct_password() -> None:
    assert verify_password("secret123", hash_password("secret123"))


def test_verify_password_rejects_wrong_password() -> None:
    assert not verify_password("wrong", hash_password("secret123"))


def test_same_password_gives_different_hashes() -> None:
    # Random salt: equal passwords can't be spotted by comparing hashes.
    assert hash_password("secret123") != hash_password("secret123")


def test_user_verify_password() -> None:
    user = User(email="a@example.edu", password_hash=hash_password("pw"), role=UserRole.ADMIN)

    assert user.verify_password("pw")
    assert not user.verify_password("other")


# --- JWT ---


def test_token_round_trip_returns_user_id() -> None:
    assert decode_access_token(create_access_token(42)) == 42


def test_expired_token_is_rejected() -> None:
    token = create_access_token(42, expires_delta=timedelta(seconds=-1))

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_signed_with_another_key_is_rejected() -> None:
    token = jwt.encode({"sub": "42", "exp": 9_999_999_999}, "another-secret-key-at-least-32-bytes")

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_tampered_token_is_rejected() -> None:
    token = create_access_token(42)
    header, payload, signature = token.split(".")
    tampered = f"{header}.{payload}.{signature[::-1]}"

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(tampered)


def test_unsigned_token_is_rejected() -> None:
    # alg "none" = no signature at all; must never be accepted.
    token = jwt.encode({"sub": "42", "exp": 9_999_999_999}, key=None, algorithm="none")

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_token_without_subject_is_rejected() -> None:
    settings = get_settings()
    token = jwt.encode(
        {"exp": 9_999_999_999}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_token_with_non_numeric_subject_is_rejected() -> None:
    settings = get_settings()
    token = jwt.encode(
        {"sub": "admin", "exp": 9_999_999_999},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)
