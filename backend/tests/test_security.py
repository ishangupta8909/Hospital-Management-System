from datetime import datetime, timedelta, timezone

import jwt
import pytest

from fastapi import HTTPException

from app.core.config import settings

from app.core.security import (
    SlidingWindowRateLimiter,
    create_staff_token,
    decode_staff_token,
    hash_password,
    verify_password,
)


def test_password_hashing():

    password = "TestPassword123!"

    hashed = hash_password(password)

    assert hashed != password

    assert verify_password(password, hashed)


def test_invalid_password():

    hashed = hash_password("CorrectPassword123!")

    assert not verify_password(
        "WrongPassword123!",
        hashed,
    )


def test_password_hash_uses_random_salt():

    password = "TestPassword123!"

    assert hash_password(password) != hash_password(password)


def test_create_and_decode_staff_token():

    token = create_staff_token()

    payload = decode_staff_token(token)

    assert payload["sub"] == "staff"
    assert payload["role"] == "staff"


def test_invalid_token():

    with pytest.raises(HTTPException) as exc:

        decode_staff_token("invalid-token")

    assert exc.value.status_code == 401


def test_expired_token():

    now = datetime.now(timezone.utc)

    payload = {
        "sub": "staff",
        "role": "staff",
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=1),
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(HTTPException) as exc:

        decode_staff_token(token)

    assert exc.value.status_code == 401


def test_invalid_session_role():

    now = datetime.now(timezone.utc)

    payload = {
        "sub": "patient",
        "role": "patient",
        "iat": now,
        "exp": now + timedelta(minutes=10),
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(HTTPException) as exc:

        decode_staff_token(token)

    assert exc.value.status_code == 401


def test_rate_limit():

    limiter = SlidingWindowRateLimiter()

    for _ in range(3):

        limiter.check(
            "test-client",
            max_requests=3,
            window_seconds=60,
        )

    with pytest.raises(HTTPException) as exc:

        limiter.check(
            "test-client",
            max_requests=3,
            window_seconds=60,
        )

    assert exc.value.status_code == 429