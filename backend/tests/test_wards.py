from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import create_staff_token
from app.main import app
from app.models.models import AuditLog, Bed, Ward


@pytest.fixture
def staff_client():

    token = create_staff_token()

    with TestClient(
        app,
        headers={
            "Authorization": f"Bearer {token}"
        },
    ) as client:

        yield client


@pytest.fixture
def ward(staff_client):

    response = staff_client.post(
        "/api/wards",
        json={
            "name": f"Test Ward {uuid4().hex[:8]}",
            "ward_type": "Private",
            "floor": "2nd Floor",
            "daily_rate": 4500,
        },
    )

    assert response.status_code == 201

    data = response.json()

    try:

        yield data

    finally:

        with SessionLocal() as db:

            row = db.get(Ward, data["id"])

            if row is not None:
                db.delete(row)

            db.commit()


@pytest.fixture
def bed(staff_client, ward):

    response = staff_client.post(
        "/api/beds",
        json={
            "ward_id": ward["id"],
            "room_no": "204",
            "bed_label": "A",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_unauthenticated_access():

    with TestClient(app) as client:

        assert client.get(
            "/api/wards"
        ).status_code == 401

        assert client.get(
            "/api/beds"
        ).status_code == 401


def test_create_ward(ward):

    assert ward["ward_type"] == "Private"
    assert ward["floor"] == "2nd Floor"
    assert ward["is_active"] is True
    assert ward["beds"] == []

    assert float(ward["daily_rate"]) == 4500


def test_duplicate_ward(staff_client, ward):

    response = staff_client.post(
        "/api/wards",
        json={"name": ward["name"]},
    )

    assert response.status_code == 409


def test_invalid_ward_name(staff_client):

    response = staff_client.post(
        "/api/wards",
        json={"name": "   "},
    )

    assert response.status_code == 422


def test_list_wards(staff_client, ward):

    response = staff_client.get("/api/wards")

    assert response.status_code == 200

    assert any(
        row["id"] == ward["id"]
        for row in response.json()
    )


def test_create_bed(bed, ward):

    assert bed["ward_id"] == ward["id"]
    assert bed["ward_name"] == ward["name"]
    assert bed["room_no"] == "204"
    assert bed["bed_label"] == "A"

    assert bed["status"] == "Available"
    assert bed["is_active"] is True


def test_duplicate_bed(staff_client, ward, bed):

    response = staff_client.post(
        "/api/beds",
        json={
            "ward_id": ward["id"],
            "room_no": bed["room_no"],
            "bed_label": bed["bed_label"],
        },
    )

    assert response.status_code == 409


def test_ward_contains_beds(staff_client, ward, bed):

    response = staff_client.get("/api/wards")

    assert response.status_code == 200

    result = next(
        row for row in response.json()
        if row["id"] == ward["id"]
    )

    assert any(
        row["id"] == bed["id"]
        for row in result["beds"]
    )


def test_bed_availability(staff_client, bed):

    response = staff_client.get(
        "/api/beds?only_available=true"
    )

    assert response.status_code == 200

    assert bed["id"] in [
        row["id"] for row in response.json()
    ]

    # Simulate occupancy using the dedicated test database.
    # Actual patient allocation belongs to the admission feature.

    with SessionLocal() as db:

        row = db.get(Bed, bed["id"])

        assert row is not None

        row.status = "Occupied"

        db.commit()

    response = staff_client.get(
        "/api/beds?only_available=true"
    )

    assert response.status_code == 200

    assert bed["id"] not in [
        row["id"] for row in response.json()
    ]


def test_inactive_ward(staff_client, ward, bed):

    with SessionLocal() as db:

        row = db.get(Ward, ward["id"])

        assert row is not None

        row.is_active = False

        db.commit()

    response = staff_client.get("/api/beds")

    assert response.status_code == 200

    assert bed["id"] not in [
        row["id"] for row in response.json()
    ]

    response = staff_client.post(
        "/api/beds",
        json={
            "ward_id": ward["id"],
            "room_no": "205",
            "bed_label": "B",
        },
    )

    assert response.status_code == 400


def test_ward_and_bed_audit_logs(ward, bed):

    with SessionLocal() as db:

        ward_audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "WARD_CREATED",
                AuditLog.entity_id == str(ward["id"]),
            ).limit(1)
        )

        bed_audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "BED_CREATED",
                AuditLog.entity_id == str(bed["id"]),
            ).limit(1)
        )

        assert ward_audit is not None
        assert bed_audit is not None