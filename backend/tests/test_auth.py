import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password, rate_limiter
from app.main import app
from app.models.models import AppSetting


@pytest.fixture
def client():

    rate_limiter.reset()

    with TestClient(app) as test_client:

        yield test_client

    rate_limiter.reset()


@pytest.fixture
def staff_password():

    password = "IntegrationTest123!"

    with SessionLocal() as db:

        setting = db.scalar(
            select(AppSetting)
            .order_by(AppSetting.id)
            .limit(1)
        )

        assert setting is not None

        original_hash = setting.staff_password_hash

        setting.staff_password_hash = hash_password(password)

        db.commit()

    try:

        yield password

    finally:

        with SessionLocal() as db:

            setting = db.scalar(
                select(AppSetting)
                .order_by(AppSetting.id)
                .limit(1)
            )

            setting.staff_password_hash = original_hash

            db.commit()


def test_successful_login(client, staff_password):

    response = client.post(
        "/api/auth/login",
        json={"password": staff_password},
    )

    assert response.status_code == 200

    assert response.json()["authenticated"] is True

    assert response.json()["role"] == "staff"

    assert settings.cookie_name in response.cookies

    assert "httponly" in response.headers[
        "set-cookie"
    ].lower()


def test_invalid_login(client, staff_password):

    response = client.post(
        "/api/auth/login",
        json={"password": "wrong-password"},
    )

    assert response.status_code == 401


def test_unauthenticated_access(client):

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_authenticated_access(client, staff_password):

    login_response = client.post(
        "/api/auth/login",
        json={"password": staff_password},
    )

    assert login_response.status_code == 200

    response = client.get("/api/auth/me")

    assert response.status_code == 200

    assert response.json()["authenticated"] is True


def test_logout(client, staff_password):

    client.post(
        "/api/auth/login",
        json={"password": staff_password},
    )

    response = client.post("/api/auth/logout")

    assert response.status_code == 200

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_change_password(client, staff_password):

    client.post(
        "/api/auth/login",
        json={"password": staff_password},
    )

    new_password = "UpdatedPassword123!"

    response = client.post(
        "/api/auth/change-password",
        json={
            "current_password": staff_password,
            "new_password": new_password,
        },
    )

    assert response.status_code == 200

    client.post("/api/auth/logout")

    old_login = client.post(
        "/api/auth/login",
        json={"password": staff_password},
    )

    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"password": new_password},
    )

    assert new_login.status_code == 200


def test_password_change_requires_authentication(client):

    response = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "old-password",
            "new_password": "new-password",
        },
    )

    assert response.status_code == 401


def test_login_rate_limit(client, staff_password):

    for _ in range(settings.login_rate_limit_max):

        response = client.post(
            "/api/auth/login",
            json={"password": "wrong-password"},
        )

        assert response.status_code == 401

    response = client.post(
        "/api/auth/login",
        json={"password": "wrong-password"},
    )

    assert response.status_code == 429