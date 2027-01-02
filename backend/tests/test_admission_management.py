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


def test_admission_movements(staff_client, allocation):
    def assert_bed_occupied():
        beds = staff_client.get("/api/beds").json()
        assigned = next(bed for bed in beds if bed["id"] == allocation["bed_id"])
        assert assigned["status"] == "Occupied"

    patient = _submit_patient(staff_client, "Test Movement Patient")
    url = f"/api/admissions/{patient['id']}"
    approved = staff_client.post(f"{url}/approve", json=allocation)
    assert approved.status_code == 200, approved.text

    movements = f"{url}/movements"
    payload = {"event_type": "Temp Out", "notes": "  Test visit  "}
    out = staff_client.post(movements, json=payload)
    assert out.status_code == 200, out.text
    assert out.json()["presence_status"] == "Temporarily Out"
    assert out.json()["bed_id"] == allocation["bed_id"]
    assert_bed_occupied()
    assert any(
        item["event_type"] == "Temp Out" and item["notes"] == "Test visit"
        for item in out.json()["movements"]
    )
    assert staff_client.post(movements, json=payload).status_code == 409

    returned = staff_client.post(movements, json={"event_type": "Returned"})
    assert returned.status_code == 200, returned.text
    assert returned.json()["presence_status"] == "In Ward"
    assert_bed_occupied()
    saved = staff_client.get(url).json()
    events = [item["event_type"] for item in saved["movements"]]
    assert events.count("Temp Out") == events.count("Returned") == 1
    assert saved["bed_id"] == allocation["bed_id"]

@pytest.fixture
def admitted_patient(
    staff_client,
    allocation,
):

    patient = _submit_patient(
        staff_client,
        "Test Movement Patient",
    )

    response = staff_client.post(
        f"/api/admissions/{patient['id']}/approve",
        json=allocation,
    )

    assert response.status_code == 200, response.text

    return response.json()

def test_patient_temporary_departure(
    staff_client,
    admitted_patient,
):

    admission_id = admitted_patient["id"]

    response = staff_client.post(
        f"/api/admissions/{admission_id}/movements",
        json={
            "event_type": "Temp Out",
            "notes": "Test temporary departure",
        },
    )

    assert response.status_code == 200

    detail = response.json()

    assert detail["status"] == "Admitted"

    assert detail["presence_status"] == "Temporarily Out"

    assert (
        detail["bed_id"]
        == admitted_patient["bed_id"]
    )

    assert any(
        movement["event_type"] == "Temp Out"
        for movement in detail["movements"]
    )

def test_patient_return(
    staff_client,
    admitted_patient,
):

    admission_id = admitted_patient["id"]

    departure = staff_client.post(
        f"/api/admissions/{admission_id}/movements",
        json={
            "event_type": "Temp Out",
            "notes": "Test departure",
        },
    )

    assert departure.status_code == 200

    returned = staff_client.post(
        f"/api/admissions/{admission_id}/movements",
        json={
            "event_type": "Returned",
            "notes": "Test return",
        },
    )

    assert returned.status_code == 200

    detail = returned.json()

    assert detail["status"] == "Admitted"

    assert detail["presence_status"] == "In Ward"

    assert (
        detail["bed_id"]
        == admitted_patient["bed_id"]
    )

    assert any(
        movement["event_type"] == "Returned"
        for movement in detail["movements"]
    )

def test_prevent_duplicate_temporary_departure(
    staff_client,
    admitted_patient,
):

    endpoint = (
        f"/api/admissions/"
        f"{admitted_patient['id']}/movements"
    )

    payload = {
        "event_type": "Temp Out",
        "notes": "Test departure",
    }

    first = staff_client.post(
        endpoint,
        json=payload,
    )

    second = staff_client.post(
        endpoint,
        json=payload,
    )

    assert first.status_code == 200

    assert second.status_code == 409

    assert second.json()["detail"] == (
        "Patient is already temporarily out."
    )

    detail = staff_client.get(
        f"/api/admissions/{admitted_patient['id']}"
    ).json()

    assert sum(
        movement["event_type"] == "Temp Out"
        for movement in detail["movements"]
    ) == 1


def test_prevent_return_without_departure(
    staff_client,
    admitted_patient,
):

    response = staff_client.post(
        f"/api/admissions/{admitted_patient['id']}/movements",
        json={
            "event_type": "Returned",
            "notes": "Invalid return",
        },
    )

    assert response.status_code == 409


def test_pending_patient_cannot_move(
    staff_client,
):

    patient = _submit_patient(
        staff_client,
        "Test Pending Movement Patient",
    )

    response = staff_client.post(
        f"/api/admissions/{patient['id']}/movements",
        json={
            "event_type": "Temp Out",
        },
    )

    assert response.status_code == 409


def test_invalid_movement_type(
    staff_client,
    admitted_patient,
):

    response = staff_client.post(
        f"/api/admissions/{admitted_patient['id']}/movements",
        json={
            "event_type": "Check-In",
        },
    )

    assert response.status_code == 422


def test_movement_requires_staff_authentication(client):

    response = client.post(
        "/api/admissions/1/movements",
        json={
            "event_type": "Temp Out",
        },
    )

    assert response.status_code == 401


def test_bed_remains_occupied_during_movement(
    staff_client,
    admitted_patient,
):

    admission_id = admitted_patient["id"]
    bed_id = admitted_patient["bed_id"]

    for event_type in ("Temp Out", "Returned"):

        response = staff_client.post(
            f"/api/admissions/{admission_id}/movements",
            json={
                "event_type": event_type,
            },
        )

        assert response.status_code == 200

        detail = response.json()

        assert detail["status"] == "Admitted"

        assert detail["bed_id"] == bed_id

        beds_response = staff_client.get(
            "/api/beds"
        )

        assert beds_response.status_code == 200

        assigned_bed = next(
            bed
            for bed in beds_response.json()
            if bed["id"] == bed_id
        )

        assert assigned_bed["status"] == "Occupied"

        available_beds = staff_client.get(
            "/api/beds?only_available=true"
        ).json()

        assert not any(
            bed["id"] == bed_id
            for bed in available_beds
        )


def test_concurrent_temporary_departures(
    staff_client,
    admitted_patient,
):

    admission_id = admitted_patient["id"]

    barrier = Barrier(2)

    def record_departure():

        barrier.wait(timeout=10)

        return staff_client.post(
            f"/api/admissions/{admission_id}/movements",
            json={
                "event_type": "Temp Out",
                "notes": "Concurrent movement request",
            },
        )

    with ThreadPoolExecutor(max_workers=2) as executor:

        future_one = executor.submit(
            record_departure
        )

        future_two = executor.submit(
            record_departure
        )

        first = future_one.result()

        second = future_two.result()

    assert sorted([
        first.status_code,
        second.status_code,
    ]) == [200, 409]

    detail = staff_client.get(
        f"/api/admissions/{admission_id}"
    ).json()

    assert sum(
        movement["event_type"] == "Temp Out"
        for movement in detail["movements"]
    ) == 1

