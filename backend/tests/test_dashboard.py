from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import rate_limiter
from app.main import app


@pytest.fixture(autouse=True)
def reset_dashboard_rate_limits():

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
            "password": settings.initial_staff_password,
        },
    )

    assert response.status_code == 200

    return client


def _dashboard(client):

    response = client.get(
        "/api/dashboard/summary"
    )

    assert response.status_code == 200, response.text

    return response.json()


def test_dashboard_requires_authentication(client):

    response = client.get(
        "/api/dashboard/summary"
    )

    assert response.status_code == 401


def test_dashboard_summary(staff_client):

    data = _dashboard(staff_client)

    assert data["patients_total"] >= 0

    assert (
        0 <= data["doctors_available"]
        <= data["doctors_total"]
    )

    assert (
        0 <= data["beds_available"]
        <= data["beds_total"]
    )

    assert (
        0 <= data["temporarily_out"]
        <= data["currently_admitted"]
    )

    assert data["pending_admissions"] >= 0

    assert data["today_checkins"] >= 0

    assert "today_discharges" not in data


def test_dashboard_bed_occupancy(staff_client):

    data = _dashboard(staff_client)

    expected = (

        round(
            data["beds_occupied"]
            / data["beds_total"]
            * 100,
            1,
        )

        if data["beds_total"]

        else 0.0

    )

    assert data["bed_occupancy_pct"] == expected

    assert (

        data["beds_available"]
        + data["beds_occupied"]
        <= data["beds_total"]

    )


def test_dashboard_previews(staff_client):

    data = _dashboard(staff_client)

    assert len(data["pending_preview"]) <= 8

    assert len(data["available_doctors"]) <= 10

    assert len(data["recent_movements"]) <= 10

    assert all(

        doctor["status"] == "Available"

        for doctor in data["available_doctors"]

    )

    assert all(

        "notes" not in movement

        for movement in data["recent_movements"]

    )


def test_dashboard_disables_caching(staff_client):

    response = staff_client.get(
        "/api/dashboard/summary"
    )

    assert response.status_code == 200

    assert (
        response.headers["Cache-Control"]
        == "no-store"
    )


def test_dashboard_updates_with_admission_workflow(
    staff_client,
):

    # Create a dedicated ward and bed for this test.

    ward = staff_client.post(
        "/api/wards",
        json={
            "name": f"Dashboard Ward {uuid4().hex[:8]}",
            "ward_type": "General",
            "floor": "Ground",
        },
    )

    assert ward.status_code == 201

    bed = staff_client.post(
        "/api/beds",
        json={
            "ward_id": ward.json()["id"],
            "room_no": "101",
            "bed_label": "A",
        },
    )

    assert bed.status_code == 201

    doctors = staff_client.get(
        "/api/doctors"
    ).json()

    doctor_id = doctors[0]["id"]

    bed_id = bed.json()["id"]

    before = _dashboard(staff_client)

    # Submit public admission request.

    metadata = staff_client.get(
        "/api/public/metadata"
    ).json()

    submitted = staff_client.post(
        "/api/public/admissions",
        data={
            "full_name": "Dashboard Test Patient",
            "gender": "Male",
            "age_years": "30",
            "phone": "9999999999",
            "address": "Test Address",
            "emergency_contact_name": "Test Guardian",
            "emergency_contact_relation": "Parent",
            "emergency_contact_phone": "9999999998",
            "reason_for_visit": "Test admission",
            "signer_name": "Dashboard Test Patient",
            "signer_relation": "Self",
            "consent_accepted": "true",
            "consent_version": metadata["consent_version"],
        },
    )

    assert submitted.status_code == 201

    after_submission = _dashboard(staff_client)

    assert (
        after_submission["patients_total"]
        == before["patients_total"] + 1
    )

    assert (
        after_submission["pending_admissions"]
        == before["pending_admissions"] + 1
    )

    # Locate the newly registered admission.

    admissions = staff_client.get(
        "/api/admissions",
        params={
            "q": submitted.json()["admission_no"],
        },
    ).json()

    admission_id = admissions[0]["id"]

    # Approve the patient and allocate bed.

    approved = staff_client.post(
        f"/api/admissions/{admission_id}/approve",
        json={
            "attending_doctor_id": doctor_id,
            "bed_id": bed_id,
            "staff_notes": "Dashboard integration test",
        },
    )

    assert approved.status_code == 200

    after_approval = _dashboard(staff_client)

    assert (
        after_approval["pending_admissions"]
        == before["pending_admissions"]
    )

    assert (
        after_approval["currently_admitted"]
        == before["currently_admitted"] + 1
    )

    assert (
        after_approval["beds_available"]
        == before["beds_available"] - 1
    )

    assert (
        after_approval["beds_occupied"]
        == before["beds_occupied"] + 1
    )

    # Record temporary departure.

    departure = staff_client.post(
        f"/api/admissions/{admission_id}/movements",
        json={
            "event_type": "Temp Out",
            "notes": "Test departure",
        },
    )

    assert departure.status_code == 200

    after_departure = _dashboard(staff_client)

    assert (
        after_departure["temporarily_out"]
        == after_approval["temporarily_out"] + 1
    )

    assert (
        after_departure["beds_occupied"]
        == after_approval["beds_occupied"]
    )

    # Record patient return.

    returned = staff_client.post(
        f"/api/admissions/{admission_id}/movements",
        json={
            "event_type": "Returned",
        },
    )

    assert returned.status_code == 200

    after_return = _dashboard(staff_client)

    assert (
        after_return["temporarily_out"]
        == after_approval["temporarily_out"]
    )

    assert (
        after_return["beds_occupied"]
        == after_approval["beds_occupied"]
    )

    assert any(

        movement["admission_id"] == admission_id

        and movement["event_type"] == "Returned"

        for movement in after_return["recent_movements"]

    )
