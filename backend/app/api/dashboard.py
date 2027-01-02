from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Response

from sqlalchemy import and_, case, func, or_, select, true
from sqlalchemy.orm import Session

from app.api.deps import require_staff
from app.core.database import get_db

from app.models.models import (
    Admission,
    Bed,
    Department,
    Doctor,
    Patient,
    PatientMovement,
    Ward,
)

from app.schemas.schemas import (
    DashboardDoctorOut,
    DashboardMetricsOut,
    DashboardMovementOut,
    DashboardPendingAdmissionOut,
    DashboardSummaryOut,
)

router = APIRouter(
    prefix="/api/dashboard",
    tags=["dashboard"],
    dependencies=[Depends(require_staff)],
)

@router.get(
    "/summary",
    response_model=DashboardSummaryOut,
)
def get_dashboard_summary(
    response: Response,
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    metrics = _get_dashboard_metrics(db)

    return DashboardSummaryOut(

        **metrics.model_dump(),

        pending_preview=_get_pending_preview(db),

        available_doctors=_get_available_doctors(db),

        recent_movements=_get_recent_movements(db),

    )

def _get_dashboard_metrics(
    db: Session,
) -> DashboardMetricsOut:

    patients_total = db.scalar(
        select(
            func.count(Patient.id)
        )
    ) or 0

    doctors_total, doctors_available = (
        _get_doctor_counts(db)
    )

    beds_total, beds_available, beds_occupied = (
        _get_bed_counts(db)
    )

    (
        pending_admissions,
        currently_admitted,
        temporarily_out,
        today_checkins,
    ) = _get_admission_counts(db)

    occupancy_pct = (

        round(
            (beds_occupied / beds_total) * 100,
            1,
        )

        if beds_total

        else 0.0

    )

    return DashboardMetricsOut(

        patients_total=int(patients_total),

        doctors_available=doctors_available,
        doctors_total=doctors_total,

        beds_available=beds_available,
        beds_occupied=beds_occupied,
        beds_total=beds_total,
        bed_occupancy_pct=occupancy_pct,

        pending_admissions=pending_admissions,
        currently_admitted=currently_admitted,
        temporarily_out=temporarily_out,

        today_checkins=today_checkins,

    )

def _get_doctor_counts(
    db: Session,
) -> tuple[int, int]:

    total, available = db.execute(

        select(
            func.count(Doctor.id),

            func.count(
                case(
                    (
                        Doctor.status == "Available",
                        Doctor.id,
                    ),
                )
            ),
        )
        .where(
            Doctor.is_active == true()
        )

    ).one()

    return int(total), int(available)


def _get_bed_counts(
    db: Session,
) -> tuple[int, int, int]:

    active_beds = (

        select(
            Admission.bed_id.label("bed_id")
        )
        .where(
            Admission.status == "Admitted",
            Admission.bed_id.is_not(None),
        )
        .distinct()
        .subquery()

    )

    occupied_condition = or_(

        Bed.status == "Occupied",

        active_beds.c.bed_id.is_not(None),

    )

    available_condition = and_(

        Bed.status == "Available",

        active_beds.c.bed_id.is_(None),

    )

    total, available, occupied = db.execute(

        select(

            func.count(Bed.id),

            func.count(
                case(
                    (
                        available_condition,
                        Bed.id,
                    ),
                )
            ),

            func.count(
                case(
                    (
                        occupied_condition,
                        Bed.id,
                    ),
                )
            ),

        )
        .select_from(Bed)

        .join(
            Ward,
            Ward.id == Bed.ward_id,
        )

        .outerjoin(
            active_beds,
            active_beds.c.bed_id == Bed.id,
        )

        .where(
            Bed.is_active == true(),
            Ward.is_active == true(),
        )

    ).one()

    return (
        int(total),
        int(available),
        int(occupied),
    )

def _get_admission_counts(
    db: Session,
) -> tuple[int, int, int, int]:

    now = datetime.now(
        timezone.utc
    ).replace(tzinfo=None)

    start_of_day = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    end_of_day = (
        start_of_day + timedelta(days=1)
    )

    latest_movements = (

        select(

            PatientMovement.admission_id.label(
                "admission_id"
            ),

            func.max(
                PatientMovement.id
            ).label("movement_id"),

        )

        .where(
            PatientMovement.event_type.in_(
                ["Temp Out", "Returned"]
            )
        )

        .group_by(
            PatientMovement.admission_id
        )

        .subquery()

    )

    pending, admitted, temporarily_out, today = db.execute(

        select(

            func.count(
                case(
                    (
                        Admission.status == "Pending",
                        Admission.id,
                    ),
                )
            ),

            func.count(
                case(
                    (
                        Admission.status == "Admitted",
                        Admission.id,
                    ),
                )
            ),

            func.count(
                case(
                    (
                        and_(
                            Admission.status == "Admitted",
                            PatientMovement.event_type == "Temp Out",
                        ),
                        Admission.id,
                    ),
                )
            ),

            func.count(
                case(
                    (
                        and_(
                            Admission.submitted_at >= start_of_day,
                            Admission.submitted_at < end_of_day,
                        ),
                        Admission.id,
                    ),
                )
            ),

        )

        .select_from(Admission)

        .outerjoin(
            latest_movements,
            latest_movements.c.admission_id == Admission.id,
        )

        .outerjoin(
            PatientMovement,
            PatientMovement.id == latest_movements.c.movement_id,
        )

    ).one()

    return (
        int(pending),
        int(admitted),
        int(temporarily_out),
        int(today),
    )


def _get_pending_preview(
    db: Session,
) -> list[DashboardPendingAdmissionOut]:

    rows = db.execute(

        select(

            Admission.id,

            Admission.admission_no,

            Patient.full_name.label("patient_name"),

            Admission.submitted_at,

        )

        .join(
            Patient,
            Patient.id == Admission.patient_id,
        )

        .where(
            Admission.status == "Pending"
        )

        .order_by(
            Admission.submitted_at.asc(),
            Admission.id.asc(),
        )

        .limit(8)

    ).mappings().all()

    return [

        DashboardPendingAdmissionOut(**row)

        for row in rows

    ]


def _get_available_doctors(
    db: Session,
) -> list[DashboardDoctorOut]:

    rows = db.execute(

        select(

            Doctor.id,

            Doctor.full_name,

            Doctor.specialization,

            Department.name.label(
                "department_name"
            ),

            Doctor.status,

        )

        .join(
            Department,
            Department.id == Doctor.department_id,
        )

        .where(

            Doctor.is_active == true(),

            Doctor.status == "Available",

        )

        .order_by(
            Doctor.full_name.asc(),
            Doctor.id.asc(),
        )

        .limit(10)

    ).mappings().all()

    return [

        DashboardDoctorOut(**row)

        for row in rows

    ]


def _get_recent_movements(
    db: Session,
) -> list[DashboardMovementOut]:

    rows = db.execute(

        select(

            PatientMovement.id,

            PatientMovement.admission_id,

            Admission.admission_no,

            Patient.full_name.label(
                "patient_name"
            ),

            PatientMovement.event_type,

            PatientMovement.event_time,

        )

        .join(
            Admission,
            Admission.id == PatientMovement.admission_id,
        )

        .join(
            Patient,
            Patient.id == Admission.patient_id,
        )

        .where(

            PatientMovement.event_type.in_([
                "Check-In",
                "Admitted",
                "Temp Out",
                "Returned",
                "Rejected",
            ])

        )

        .order_by(

            PatientMovement.event_time.desc(),

            PatientMovement.id.desc(),

        )

        .limit(10)

    ).mappings().all()

    return [

        DashboardMovementOut(**row)

        for row in rows

    ]


def _get_recent_movements(
    db: Session,
) -> list[DashboardMovementOut]:

    rows = db.execute(

        select(

            PatientMovement.id,

            PatientMovement.admission_id,

            Admission.admission_no,

            Patient.full_name.label(
                "patient_name"
            ),

            PatientMovement.event_type,

            PatientMovement.event_time,

        )

        .join(
            Admission,
            Admission.id == PatientMovement.admission_id,
        )

        .join(
            Patient,
            Patient.id == Admission.patient_id,
        )

        .where(

            PatientMovement.event_type.in_([
                "Check-In",
                "Admitted",
                "Temp Out",
                "Returned",
                "Rejected",
            ])

        )

        .order_by(

            PatientMovement.event_time.desc(),

            PatientMovement.id.desc(),

        )

        .limit(10)

    ).mappings().all()

    return [

        DashboardMovementOut(**row)

        for row in rows

    ]

