from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_staff
from app.core.database import get_db

from app.models.models import (
    Admission,
    Bed,
    Patient,
)

from app.schemas.schemas import (
    AdmissionDetailOut,
    AdmissionStatus,
    AdmissionSummaryOut,
    MovementOut,
    PatientOut,
)

def _prevent_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(
    prefix="/api/admissions",
    tags=["admissions"],
    dependencies=[
        Depends(require_staff),
        Depends(_prevent_caching),
    ],
)


def _serialize_summary(
    admission: Admission,
) -> AdmissionSummaryOut:

    return AdmissionSummaryOut(
        id=admission.id,
        admission_no=admission.admission_no,
        uhid=admission.patient.uhid,
        patient_name=admission.patient.full_name,
        patient_phone=admission.patient.phone,
        status=admission.status,

        attending_doctor_name=(
            admission.attending_doctor.full_name
            if admission.attending_doctor
            else None
        ),

        preferred_doctor_name=(
            admission.preferred_doctor.full_name
            if admission.preferred_doctor
            else None
        ),

        bed_label=(
            f"{admission.bed.room_no}-{admission.bed.bed_label}"
            if admission.bed
            else None
        ),

        ward_name=(
            admission.bed.ward.name
            if admission.bed and admission.bed.ward
            else None
        ),

        preferred_ward_name=(
            admission.preferred_ward.name
            if admission.preferred_ward
            else None
        ),

        reason_for_visit=admission.reason_for_visit,
        submitted_at=admission.submitted_at,
        admitted_at=admission.admitted_at,
        discharged_at=admission.discharged_at,
    )


@router.get(
    "",
    response_model=list[AdmissionSummaryOut],
)
def list_admissions(
    status_filter: AdmissionStatus | Literal["All"] | None = Query(
        default=None,
        alias="status",
    ),
    q: str = Query(
        default="",
        max_length=100,
    ),
    db: Session = Depends(get_db),
):

    stmt = (
        select(Admission)
        .join(
            Patient,
            Patient.id == Admission.patient_id,
        )
        .options(
            selectinload(Admission.patient),
            selectinload(Admission.attending_doctor),
            selectinload(Admission.preferred_doctor),
            selectinload(Admission.preferred_ward),
            selectinload(Admission.bed).selectinload(
                Bed.ward
            ),
        )
    )

    if status_filter and status_filter != "All":
        stmt = stmt.where(
            Admission.status == status_filter
        )

    search = q.strip()

    if search:
        stmt = stmt.where(
            or_(
                Admission.admission_no.icontains(
                    search, autoescape=True
                ),
                Patient.uhid.icontains(
                    search, autoescape=True
                ),
                Patient.full_name.icontains(
                    search, autoescape=True
                ),
                Patient.phone.icontains(
                    search, autoescape=True
                ),
            )
        )

    rows = db.scalars(
        stmt.order_by(
            Admission.submitted_at.desc(),
            Admission.id.desc(),
        ).limit(200)
    ).all()

    return [
        _serialize_summary(admission)
        for admission in rows
    ]


def _load_admission(
    db: Session,
    admission_id: int,
) -> Admission:

    admission = db.scalar(
        select(Admission)
        .options(
            selectinload(Admission.patient),
            selectinload(Admission.preferred_doctor),
            selectinload(Admission.attending_doctor),
            selectinload(Admission.preferred_ward),
            selectinload(Admission.bed).selectinload(
                Bed.ward
            ),
            selectinload(Admission.movements),
        )
        .where(Admission.id == admission_id)
        .execution_options(populate_existing=True)
    )

    if admission is None:
        raise HTTPException(
            status_code=404,
            detail="Admission record not found.",
        )

    return admission


def _serialize_detail(
    admission: Admission,
) -> AdmissionDetailOut:

    return AdmissionDetailOut(
        id=admission.id,
        admission_no=admission.admission_no,
        status=admission.status,

        patient=PatientOut.model_validate(
            admission.patient
        ),

        preferred_doctor_id=admission.preferred_doctor_id,

        preferred_doctor_name=(
            admission.preferred_doctor.full_name
            if admission.preferred_doctor
            else None
        ),

        attending_doctor_id=admission.attending_doctor_id,

        attending_doctor_name=(
            admission.attending_doctor.full_name
            if admission.attending_doctor
            else None
        ),

        preferred_ward_id=admission.preferred_ward_id,

        preferred_ward_name=(
            admission.preferred_ward.name
            if admission.preferred_ward
            else None
        ),

        bed_id=admission.bed_id,

        bed_label=(
            admission.bed.bed_label
            if admission.bed
            else None
        ),

        room_no=(
            admission.bed.room_no
            if admission.bed
            else None
        ),

        ward_name=(
            admission.bed.ward.name
            if admission.bed and admission.bed.ward
            else None
        ),

        reason_for_visit=admission.reason_for_visit,
        allergies=admission.allergies,
        medical_history=admission.medical_history,
        current_medications=admission.current_medications,

        signer_name=admission.signer_name,
        signer_relation=admission.signer_relation,
        consent_version=admission.consent_version,

        consent_accepted_at=admission.consent_accepted_at,

        submitted_at=admission.submitted_at,
        admitted_at=admission.admitted_at,
        discharged_at=admission.discharged_at,

        staff_notes=admission.staff_notes,

        movements=[
            MovementOut.model_validate(movement)
            for movement in admission.movements
        ],
    )


@router.get(
    "/{admission_id}",
    response_model=AdmissionDetailOut,
)
def get_admission(
    admission_id: int,
    db: Session = Depends(get_db),
):

    admission = _load_admission(
        db,
        admission_id,
    )

    return _serialize_detail(admission)
