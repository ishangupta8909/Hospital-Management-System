from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import HTTPException, status
from app.core.config import settings


def hash_password(plain_password: str) -> str:
    hashed = bcrypt.hashpw(
        plain_password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    )

    return hashed.decode("utf-8")


def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:

    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )

    except (ValueError, TypeError):
        return False


def create_staff_token(subject: str = "staff") -> str:

    now = datetime.now(timezone.utc)

    exp = now + timedelta(
        minutes=settings.jwt_expire_minutes
    )

    payload = {
        "sub": subject,
        "role": "staff",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_staff_token(token: str) -> dict:

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={
                "require": ["sub", "role", "iat", "exp"]
            },
        )

        if payload.get("role") != "staff":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session role.",
            )

        return payload

    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again.",
        ) from exc

    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        ) from exc
        
class SlidingWindowRateLimiter:
    """
    Thread-safe in-memory sliding window rate limiter
    for v1 single-container deployment.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()

        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(
        self,
        key: str,
        max_requests: int,
        window_seconds: int,
    ) -> None:

        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:

            dq = self._hits[key]

            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= max_requests:

                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=(
                        "Too many requests. "
                        "Please wait a few minutes and try again."
                    ),
                )

            dq.append(now)

    def reset(self) -> None:

        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()