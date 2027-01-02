from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
)

from sqlalchemy import or_, select, true, update
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_staff
from app.core.database import get_db

from app.models.models import (
    Admission,
    Bed,
    Doctor,
    Patient,
    PatientMovement,
    Ward,
)

from app.schemas.schemas import (
    AdmissionDetailOut,
    AdmissionStatus,
    AdmissionSummaryOut,
    ApproveAdmissionRequest,
    CreateMovementRequest,
    MovementOut,
    PatientOut,
    PatientPresence,
    RejectAdmissionRequest,
)

from app.services.audit import log_audit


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
        presence_status=_get_presence_status(admission),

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
            selectinload(Admission.movements),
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


def _lock_admission_for_update(
    db: Session,
    admission_id: int,
) -> Admission:

    locked_id = db.scalar(
        select(Admission.id)
        .where(
            Admission.id == admission_id
        )
        .with_hint(
            Admission.__table__,
            "WITH (UPDLOCK, HOLDLOCK)",
            dialect_name="mssql",
        )
    )

    if locked_id is None:

        raise HTTPException(
            status_code=404,
            detail="Admission record not found.",
        )

    return _load_admission(
        db,
        admission_id,
    )


def _get_presence_status(
    admission: Admission,
) -> PatientPresence | None:

    if admission.status != "Admitted":
        return None

    latest_movement = max(
        (
            movement
            for movement in admission.movements
            if movement.event_type in {
                "Temp Out",
                "Returned",
            }
        ),
        key=lambda movement: movement.id,
        default=None,
    )

    if (
        latest_movement is not None
        and latest_movement.event_type == "Temp Out"
    ):
        return "Temporarily Out"

    return "In Ward"


def _serialize_detail(
    admission: Admission,
) -> AdmissionDetailOut:

    return AdmissionDetailOut(
        id=admission.id,
        admission_no=admission.admission_no,
        status=admission.status,
        presence_status=_get_presence_status(admission),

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

def _require_pending_admission(
    db: Session,
    admission_id: int,
) -> Admission:
    admission = db.get(Admission, admission_id)
    if admission is None:
        raise HTTPException(status_code=404, detail="Admission record not found.")
    if admission.status != "Pending":
        raise HTTPException(status_code=409, detail="Admission is no longer pending.")
    return admission


def _transition_pending_admission(
    db: Session,
    admission_id: int,
    **changes: object,
) -> None:
    # Recheck the status atomically after claiming the bed.
    result = db.execute(
        update(Admission)
        .where(
            Admission.id == admission_id,
            Admission.status == "Pending",
        )
        .values(**changes)
        .returning(Admission.id)
        .execution_options(synchronize_session=False)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=409, detail="Admission is no longer pending.")


def _claim_available_bed(
    db: Session,
    bed_id: int,
) -> Bed:

    bed = db.scalar(
        select(Bed)
        .options(selectinload(Bed.ward))
        .where(Bed.id == bed_id)
    )

    if bed is None or not bed.is_active:
        raise HTTPException(
            status_code=400,
            detail="Selected bed not found or inactive.",
        )

    if bed.ward is None or not bed.ward.is_active:
        raise HTTPException(
            status_code=400,
            detail="Selected ward is inactive.",
        )

    occupied_bed_ids = select(
        Admission.bed_id
    ).where(
        Admission.status == "Admitted",
        Admission.bed_id.is_not(None),
    )

    active_ward_ids = select(Ward.id).where(
        Ward.is_active == true()
    )

    result = db.execute(
        update(Bed)
        .where(
            Bed.id == bed_id,
            Bed.is_active == true(),
            Bed.status == "Available",
            Bed.ward_id.in_(active_ward_ids),
            Bed.id.not_in(occupied_bed_ids),
        )
        .values(status="Occupied")
        .returning(Bed.id)
        .execution_options(
            synchronize_session=False
        )
    )

    claimed_id = result.scalar_one_or_none()

    if claimed_id is None:
        raise HTTPException(
            status_code=409,
            detail=(
                "Selected bed is no longer available. "
                "Please select another bed."
            ),
        )

    return bed


@router.post(
    "/{admission_id}/approve",
    response_model=AdmissionDetailOut,
)
def approve_admission(
    admission_id: int,
    payload: ApproveAdmissionRequest,
    request: Request,
    db: Session = Depends(get_db),
):

    try:
        admission = _require_pending_admission(
            db,
            admission_id,
        )

        doctor = db.get(
            Doctor,
            payload.attending_doctor_id,
        )

        if doctor is None or not doctor.is_active:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Attending doctor not found or inactive."
                ),
            )

        # 1. Atomically claim the selected bed

        bed = _claim_available_bed(
            db,
            payload.bed_id,
        )

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        # 2. Atomically transition the admission

        _transition_pending_admission(
            db,
            admission_id,
            status="Admitted",
            attending_doctor_id=doctor.id,
            bed_id=bed.id,
            admitted_at=now,
            staff_notes=payload.staff_notes.strip(),
        )

        # 3. Record the assigned bed

        bed_label = (
            f"{bed.ward.name} / "
            f"Room {bed.room_no} / "
            f"Bed {bed.bed_label}"
        )

        # 4. Record patient movement

        movement = PatientMovement(
            admission_id=admission_id,
            event_type="Admitted",
            event_time=now,
            to_bed_label=bed_label,
            notes=(
                f"Approved and assigned to "
                f"{doctor.full_name}."
            ),
        )

        db.add(movement)

        # 5. Record audit activity

        log_audit(
            db,
            action="APPROVE_ADMISSION",
            entity_type="admission",
            entity_id=admission.admission_no,
            details=(
                f"Assigned {doctor.full_name}, "
                f"{bed_label}"
            ),
            request=request,
        )

        # 6. Flush and prepare response

        db.flush()

        response = _serialize_detail(
            _load_admission(
                db,
                admission_id,
            )
        )

        # 7. Commit the entire transaction

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


@router.post(
    "/{admission_id}/reject",
    response_model=AdmissionDetailOut,
)
def reject_admission(
    admission_id: int,
    payload: RejectAdmissionRequest,
    request: Request,
    db: Session = Depends(get_db),
):

    reason = payload.reason.strip()

    if len(reason) < 2:
        raise HTTPException(
            status_code=400,
            detail="A valid rejection reason is required.",
        )

    try:
        admission = _require_pending_admission(
            db,
            admission_id,
        )

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        # Update admission only if still Pending

        _transition_pending_admission(
            db,
            admission_id,
            status="Rejected",
            staff_notes=reason,
        )

        # Record rejection event

        db.add(
            PatientMovement(
                admission_id=admission_id,
                event_type="Rejected",
                event_time=now,
                notes=reason,
            )
        )

        # Record audit activity

        log_audit(
            db,
            action="REJECT_ADMISSION",
            entity_type="admission",
            entity_id=admission.admission_no,
            details="Admission request rejected.",
            request=request,
        )

        db.flush()

        response = _serialize_detail(
            _load_admission(
                db,
                admission_id,
            )
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def _validate_movement(
    admission: Admission,
    event_type: str,
) -> None:

    if admission.status != "Admitted":

        raise HTTPException(
            status_code=409,
            detail=(
                "Movements can only be recorded "
                "for admitted patients."
            ),
        )

    if (
        admission.bed_id is None
        or admission.bed is None
        or admission.bed.status != "Occupied"
    ):

        raise HTTPException(
            status_code=409,
            detail=(
                "Admission does not have a valid "
                "occupied bed assignment."
            ),
        )

    current_presence = _get_presence_status(
        admission
    )

    if (
        event_type == "Temp Out"
        and current_presence == "Temporarily Out"
    ):

        raise HTTPException(
            status_code=409,
            detail="Patient is already temporarily out.",
        )

    if (
        event_type == "Returned"
        and current_presence != "Temporarily Out"
    ):

        raise HTTPException(
            status_code=409,
            detail=(
                "Patient must be temporarily out "
                "before recording a return."
            ),
        )


@router.post(
    "/{admission_id}/movements",
    response_model=AdmissionDetailOut,
)
def add_movement(
    admission_id: int,
    payload: CreateMovementRequest,
    request: Request,
    db: Session = Depends(get_db),
):

    try:

        # 1. Lock admission for concurrent updates

        admission = _lock_admission_for_update(
            db,
            admission_id,
        )

        # 2. Validate movement transition

        _validate_movement(
            admission,
            payload.event_type,
        )

        # 3. Generate server-side timestamp

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        # 4. Create movement record

        movement = PatientMovement(
            admission_id=admission.id,
            event_type=payload.event_type,
            event_time=now,
            notes=payload.notes.strip(),
        )

        db.add(movement)

        # 5. Record audit activity

        log_audit(
            db,
            action="MOVEMENT_LOGGED",
            entity_type="admission",
            entity_id=admission.admission_no,
            details=payload.event_type,
            request=request,
        )

        # 6. Flush changes

        db.flush()

        # 7. Reload complete admission details

        response = _serialize_detail(
            _load_admission(
                db,
                admission_id,
            )
        )

        # 8. Commit movement and audit together

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise
