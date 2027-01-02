from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import create_staff_token
from app.main import app
from app.models.models import (
    AuditLog,
    Department,
    Doctor,
)


@pytest.fixture
def staff_client():

    token = create_staff_token()

    with TestClient(
        app,
        headers={
            "Authorization": f"Bearer {token}",
        },
    ) as client:

        yield client


@pytest.fixture
def department(staff_client):

    name = f"Test Department {uuid4().hex[:8]}"

    response = staff_client.post(
        "/api/departments",
        json={"name": name},
    )

    assert response.status_code == 201

    data = response.json()

    try:

        yield data

    finally:

        with SessionLocal() as db:

            doctors = db.scalars(
                select(Doctor).where(
                    Doctor.department_id == data["id"]
                )
            ).all()

            for doctor in doctors:
                db.delete(doctor)

            db.flush()

            row = db.get(Department, data["id"])

            if row is not None:
                db.delete(row)

            db.commit()


def doctor_payload(department_id: int) -> dict:

    return {
        "full_name": "Dr. Integration Test",
        "specialization": "Cardiology",
        "qualification": "MBBS, MD",
        "department_id": department_id,
        "consultation_fee": 1200,
        "status": "Available",
        "schedules": [
            {
                "day_of_week": 0,
                "start_time": "09:00",
                "end_time": "13:00",
                "notes": "Morning OPD",
            }
        ],
    }


@pytest.fixture
def doctor(staff_client, department):

    response = staff_client.post(
        "/api/doctors",
        json=doctor_payload(department["id"]),
    )

    assert response.status_code == 201

    return response.json()


def test_unauthenticated_access():

    with TestClient(app) as client:

        assert client.get(
            "/api/departments"
        ).status_code == 401

        assert client.get(
            "/api/doctors"
        ).status_code == 401


def test_list_departments(staff_client, department):

    response = staff_client.get("/api/departments")

    assert response.status_code == 200

    assert any(
        row["id"] == department["id"]
        for row in response.json()
    )


def test_duplicate_department(staff_client, department):

    response = staff_client.post(
        "/api/departments",
        json={"name": department["name"]},
    )

    assert response.status_code == 409


def test_invalid_department_name(staff_client):

    response = staff_client.post(
        "/api/departments",
        json={"name": "   "},
    )

    assert response.status_code == 422


def test_create_doctor(doctor, department):

    assert doctor["department_id"] == department["id"]

    assert doctor["department_name"] == department["name"]

    assert doctor["status"] == "Available"

    assert len(doctor["schedules"]) == 1


def test_list_doctors(staff_client, doctor):

    response = staff_client.get("/api/doctors")

    assert response.status_code == 200

    assert any(
        row["id"] == doctor["id"]
        for row in response.json()
    )


def test_update_doctor(staff_client, doctor):

    response = staff_client.put(
        f"/api/doctors/{doctor['id']}",
        json={
            "specialization": "General Medicine",
            "consultation_fee": 1500,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["specialization"] == "General Medicine"

    assert float(result["consultation_fee"]) == 1500

    assert result["full_name"] == doctor["full_name"]


def test_replace_doctor_schedule(staff_client, doctor):

    response = staff_client.put(
        f"/api/doctors/{doctor['id']}",
        json={
            "schedules": [
                {
                    "day_of_week": 2,
                    "start_time": "10:00",
                    "end_time": "14:00",
                    "notes": "Updated OPD",
                }
            ]
        },
    )

    assert response.status_code == 200

    schedules = response.json()["schedules"]

    assert len(schedules) == 1

    assert schedules[0]["day_of_week"] == 2

    assert schedules[0]["start_time"] == "10:00"


def test_invalid_schedule(staff_client, doctor):

    response = staff_client.put(
        f"/api/doctors/{doctor['id']}",
        json={
            "schedules": [
                {
                    "day_of_week": 0,
                    "start_time": "15:00",
                    "end_time": "09:00",
                }
            ]
        },
    )

    assert response.status_code == 422


def test_overlapping_schedules(staff_client, doctor):

    response = staff_client.put(
        f"/api/doctors/{doctor['id']}",
        json={
            "schedules": [
                {
                    "day_of_week": 0,
                    "start_time": "09:00",
                    "end_time": "12:00",
                },
                {
                    "day_of_week": 0,
                    "start_time": "11:00",
                    "end_time": "14:00",
                },
            ]
        },
    )

    assert response.status_code == 422


def test_update_doctor_status(staff_client, doctor):

    response = staff_client.patch(
        f"/api/doctors/{doctor['id']}/status",
        json={"status": "On Leave"},
    )

    assert response.status_code == 200

    assert response.json()["status"] == "On Leave"


def test_invalid_doctor_status(staff_client, doctor):

    response = staff_client.patch(
        f"/api/doctors/{doctor['id']}/status",
        json={"status": "Invalid"},
    )

    assert response.status_code == 422


def test_deactivate_doctor(staff_client, doctor):

    response = staff_client.put(
        f"/api/doctors/{doctor['id']}",
        json={"is_active": False},
    )

    assert response.status_code == 200

    active_doctors = staff_client.get(
        "/api/doctors"
    ).json()

    assert doctor["id"] not in [
        row["id"] for row in active_doctors
    ]

    all_doctors = staff_client.get(
        "/api/doctors?include_inactive=true"
    ).json()

    assert doctor["id"] in [
        row["id"] for row in all_doctors
    ]


def test_doctor_creation_audit(doctor):

    with SessionLocal() as db:

        audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "DOCTOR_CREATED",
                AuditLog.entity_type == "doctor",
                AuditLog.entity_id == str(doctor["id"]),
            ).limit(1)
        )

        assert audit is not None