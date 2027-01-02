from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import rate_limiter
from app.main import app


@pytest.fixture(autouse=True)
def reset_rate_limits():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def staff_client(client):

    response = client.post(
        "/api/auth/login",
        json={
            "password": settings.initial_staff_password
        },
    )

    assert response.status_code == 200

    return client


def _submit_patient(client, name: str):

    metadata = client.get(
        "/api/public/metadata"
    ).json()

    response = client.post(
        "/api/public/admissions",
        data={
            "full_name": name,
            "age_years": "41",
            "gender": "Female",
            "phone": "9988776655",
            "address": "Test residential address",
            "emergency_contact_name": "Test Guardian",
            "emergency_contact_relation": "Sibling",
            "emergency_contact_phone": "9988770000",
            "reason_for_visit": "Test observation admission",
            "signer_name": name,
            "signer_relation": "Self",
            "consent_accepted": "true",
            "consent_version": metadata["consent_version"],
        },
    )

    assert response.status_code == 201, response.text

    receipt = response.json()

    response = client.get(
        "/api/admissions",
        params={
            "q": receipt["admission_no"],
        },
    )

    assert response.status_code == 200

    rows = response.json()

    assert len(rows) == 1

    return rows[0]


@pytest.fixture
def allocation(staff_client):

    # Create a unique ward and bed for each test

    ward_response = staff_client.post(
        "/api/wards",
        json={
            "name": f"Test Ward {uuid4().hex[:8]}",
            "ward_type": "General",
            "floor": "Ground",
        },
    )

    assert ward_response.status_code == 201

    ward_id = ward_response.json()["id"]

    bed_response = staff_client.post(
        "/api/beds",
        json={
            "ward_id": ward_id,
            "room_no": "101",
            "bed_label": "A",
        },
    )

    assert bed_response.status_code == 201

    doctors = staff_client.get(
        "/api/doctors"
    ).json()

    return {
        "attending_doctor_id": doctors[0]["id"],
        "bed_id": bed_response.json()["id"],
        "staff_notes": "Patient details verified",
    }


def test_staff_authentication_required(client):

    assert client.get(
        "/api/admissions"
    ).status_code == 401

    assert client.get(
        "/api/admissions/1"
    ).status_code == 401


def test_list_and_search_admissions(staff_client):

    patient = _submit_patient(
        staff_client,
        "Test Search Patient",
    )

    response = staff_client.get(
        "/api/admissions",
        params={
            "status": "Pending",
            "q": patient["admission_no"],
        },
    )

    assert response.status_code == 200

    rows = response.json()

    assert len(rows) == 1
    assert rows[0]["status"] == "Pending"
    assert rows[0]["patient_name"] == "Test Search Patient"


def test_admission_details(staff_client):

    patient = _submit_patient(
        staff_client,
        "Test Detail Patient",
    )

    response = staff_client.get(
        f"/api/admissions/{patient['id']}"
    )

    assert response.status_code == 200

    detail = response.json()

    assert detail["status"] == "Pending"
    assert detail["bed_id"] is None
    assert detail["attending_doctor_id"] is None

    assert (
        detail["patient"]["full_name"]
        == "Test Detail Patient"
    )

    assert any(
        item["event_type"] == "Check-In"
        for item in detail["movements"]
    )


def test_approve_admission(
    staff_client,
    allocation,
):

    patient = _submit_patient(
        staff_client,
        "Test Approval Patient",
    )

    response = staff_client.post(
        f"/api/admissions/{patient['id']}/approve",
        json=allocation,
    )

    assert response.status_code == 200, response.text

    detail = response.json()

    assert detail["status"] == "Admitted"

    assert (
        detail["bed_id"]
        == allocation["bed_id"]
    )

    assert (
        detail["attending_doctor_id"]
        == allocation["attending_doctor_id"]
    )

    assert detail["admitted_at"] is not None

    assert any(
        item["event_type"] == "Admitted"
        for item in detail["movements"]
    )

    beds = staff_client.get(
        "/api/beds?only_available=true"
    ).json()

    assert not any(
        bed["id"] == allocation["bed_id"]
        for bed in beds
    )


def test_prevent_double_bed_allocation(
    staff_client,
    allocation,
):

    first = _submit_patient(
        staff_client,
        "Test First Patient",
    )

    second = _submit_patient(
        staff_client,
        "Test Second Patient",
    )

    approved = staff_client.post(
        f"/api/admissions/{first['id']}/approve",
        json=allocation,
    )

    assert approved.status_code == 200

    conflict = staff_client.post(
        f"/api/admissions/{second['id']}/approve",
        json=allocation,
    )

    assert conflict.status_code == 409

    detail = staff_client.get(
        f"/api/admissions/{second['id']}"
    ).json()

    assert detail["status"] == "Pending"
    assert detail["bed_id"] is None


def test_reject_admission(staff_client):

    patient = _submit_patient(
        staff_client,
        "Test Rejection Patient",
    )

    response = staff_client.post(
        f"/api/admissions/{patient['id']}/reject",
        json={
            "reason": "Incomplete documentation",
        },
    )

    assert response.status_code == 200

    detail = response.json()

    assert detail["status"] == "Rejected"
    assert detail["bed_id"] is None

    assert (
        detail["staff_notes"]
        == "Incomplete documentation"
    )

    assert any(
        item["event_type"] == "Rejected"
        for item in detail["movements"]
    )


def test_cannot_approve_rejected_admission(
    staff_client,
    allocation,
):

    patient = _submit_patient(
        staff_client,
        "Test Rejected Patient",
    )

    rejected = staff_client.post(
        f"/api/admissions/{patient['id']}/reject",
        json={
            "reason": "Incomplete documentation",
        },
    )

    assert rejected.status_code == 200

    response = staff_client.post(
        f"/api/admissions/{patient['id']}/approve",
        json=allocation,
    )

    assert response.status_code == 409


def test_concurrent_bed_allocation(
    staff_client,
    allocation,
):

    first = _submit_patient(
        staff_client,
        "Concurrent Patient One",
    )

    second = _submit_patient(
        staff_client,
        "Concurrent Patient Two",
    )

    barrier = Barrier(2)

    def approve(admission_id: int):

        barrier.wait(timeout=10)

        return staff_client.post(
            f"/api/admissions/{admission_id}/approve",
            json=allocation,
        )

    with ThreadPoolExecutor(max_workers=2) as executor:

        future_one = executor.submit(
            approve,
            first["id"],
        )

        future_two = executor.submit(
            approve,
            second["id"],
        )

        response_one = future_one.result()
        response_two = future_two.result()

    assert sorted([
        response_one.status_code,
        response_two.status_code,
    ]) == [200, 409]
