from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import engine, get_db
from app.core.security import rate_limiter
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client, engine.connect() as connection:
        transaction = connection.begin()

        def test_db():
            with Session(bind=connection, autoflush=False, join_transaction_mode="rollback_only") as db:
                yield db

        app.dependency_overrides[get_db] = test_db
        try:
            yield test_client
        finally:
            del app.dependency_overrides[get_db]
            transaction.rollback()


@pytest.fixture(autouse=True)
def reset_public_rate_limiter():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture
def admission_form(client):

    metadata_response = client.get(
        "/api/public/metadata"
    )

    assert metadata_response.status_code == 200

    metadata = metadata_response.json()

    return {
        "full_name": "Test Patient",
        "age_years": "34",
        "gender": "Male",
        "blood_group": "O+",
        "phone": "9999999999",
        "email": "patient@example.com",
        "address": "Test residential address",
        "emergency_contact_name": "Test Guardian",
        "emergency_contact_relation": "Parent",
        "emergency_contact_phone": "9999999998",
        "reason_for_visit": "Test admission request",
        "medical_history": "",
        "allergies": "",
        "current_medications": "",
        "preferred_doctor_id": str(
            metadata["doctors"][0]["id"]
        ),
        "preferred_ward_id": str(
            metadata["wards"][0]["id"]
        ),
        "signer_name": "Test Patient",
        "signer_relation": "Self",
        "consent_accepted": "true",
        "consent_version": metadata["consent_version"],
    }


def test_public_metadata(client):

    response = client.get("/api/public/metadata")

    assert response.status_code == 200

    data = response.json()

    assert data["clinic_name"]
    assert data["consent_text"]
    assert data["consent_version"]
    assert len(data["doctors"]) > 0
    assert len(data["wards"]) > 0

    assert "staff_password_hash" not in data


def test_public_admission_submission(
    client,
    admission_form,
):

    response = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert response.status_code == 201, response.text

    receipt = response.json()

    assert receipt["admission_no"].startswith(
        f"{settings.admission_id_prefix.upper()}-"
    )

    assert receipt["uhid"].startswith(
        f"{settings.clinic_id_prefix.upper()}-"
    )

    assert receipt["patient_name"] == "Test Patient"
    assert receipt["status"] == "Pending"


def test_admission_without_preferences(
    client,
    admission_form,
):

    admission_form["preferred_doctor_id"] = ""
    admission_form["preferred_ward_id"] = ""

    response = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "Pending"


@pytest.mark.parametrize(
    "field,value,expected_status",
    [
        ("consent_accepted", "false", 400),
        ("consent_version", "outdated-version", 409),
        ("age_years", "150", 400),
        ("age_years", "abc", 400),
        ("date_of_birth", "2999-01-01", 400),
        ("email", "not-an-email", 400),
        ("preferred_doctor_id", "-1", 400),
        ("preferred_ward_id", "invalid", 400),
        ("full_name", "  ", 400),
    ],
)
def test_invalid_admission(
    client,
    admission_form,
    field,
    value,
    expected_status,
):

    admission_form[field] = value

    response = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert response.status_code == expected_status


def test_pending_admission_does_not_allocate_bed(
    client,
    admission_form,
):

    before = client.get(
        "/api/public/metadata"
    ).json()

    response = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert response.status_code == 201

    after = client.get(
        "/api/public/metadata"
    ).json()

    before_counts = {
        ward["id"]: ward["available_beds"]
        for ward in before["wards"]
    }

    after_counts = {
        ward["id"]: ward["available_beds"]
        for ward in after["wards"]
    }

    assert before_counts == after_counts


def test_unique_admission_identifiers(
    client,
    admission_form,
):

    first = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    second = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert (
        first.json()["admission_no"]
        != second.json()["admission_no"]
    )

    assert first.json()["uhid"] != second.json()["uhid"]


def test_public_admission_rate_limit(
    client,
    admission_form,
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "public_admit_rate_limit_max",
        1,
    )

    first = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    second = client.post(
        "/api/public/admissions",
        data=admission_form,
    )

    assert first.status_code == 201
    assert second.status_code == 429
