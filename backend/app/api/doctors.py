from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    status,
)

from sqlalchemy import select, true
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_staff
from app.core.database import get_db

from app.models.models import (
    Department,
    Doctor,
    DoctorSchedule,
)

from app.schemas.schemas import (
    DepartmentCreate,
    DepartmentOut,
    DoctorCreate,
    DoctorOut,
    DoctorScheduleOut,
    DoctorUpdate,
    DoctorStatusUpdate,
)
from app.services.audit import log_audit


router = APIRouter(
    prefix="/api",
    tags=["doctors"],
    dependencies=[Depends(require_staff)],
)


@router.get(
    "/departments",
    response_model=list[DepartmentOut],
)
def list_departments(
    db: Session = Depends(get_db),
):

    rows = db.scalars(
        select(Department)
        .order_by(Department.name)
    ).all()

    return [
        DepartmentOut.model_validate(row)
        for row in rows
    ]


@router.post(
    "/departments",
    response_model=DepartmentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    db: Session = Depends(get_db),
):

    name = payload.name

    existing = db.scalar(
        select(Department)
        .where(Department.name == name)
    )

    if existing is not None:

        raise HTTPException(
            status_code=409,
            detail="Department already exists.",
        )

    department = Department(
        name=name,
        is_active=True,
    )

    try:

        db.add(department)
        db.flush()

        log_audit(
            db,
            action="DEPARTMENT_CREATED",
            entity_type="department",
            entity_id=department.id,
            details=f"Added {department.name}",
            request=request,
        )

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Department conflicts with an existing record.",
        ) from exc

    db.refresh(department)

    return DepartmentOut.model_validate(department)


@router.get(
    "/doctors",
    response_model=list[DoctorOut],
)
def list_doctors(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):

    stmt = select(Doctor).options(
        selectinload(Doctor.department),
        selectinload(Doctor.schedules),
    )

    if not include_inactive:

        stmt = stmt.where(
            Doctor.is_active == true()
        )

    rows = db.scalars(
        stmt.order_by(Doctor.full_name)
    ).all()

    return [
        _serialize_doctor(doctor)
        for doctor in rows
    ]
def _serialize_doctor(doctor: Doctor) -> DoctorOut:

    return DoctorOut(
        id=doctor.id,
        full_name=doctor.full_name,
        specialization=doctor.specialization,
        qualification=doctor.qualification,
        registration_no=doctor.registration_no,
        phone=doctor.phone,
        consultation_fee=doctor.consultation_fee,
        department_id=doctor.department_id,
        department_name=(
            doctor.department.name
            if doctor.department
            else ""
        ),
        status=doctor.status,
        is_active=doctor.is_active,
        schedules=[
            DoctorScheduleOut.model_validate(schedule)
            for schedule in doctor.schedules
        ],
    )

def _load_doctor(
    db: Session,
    doctor_id: int,
) -> Doctor:

    doctor = db.scalar(
        select(Doctor)
        .options(
            selectinload(Doctor.department),
            selectinload(Doctor.schedules),
        )
        .where(Doctor.id == doctor_id)
        .execution_options(populate_existing=True)
    )

    if doctor is None:

        raise HTTPException(
            status_code=404,
            detail="Doctor not found.",
        )

    return doctor

def _require_active_department(
    db: Session,
    department_id: int,
) -> Department:

    department = db.get(
        Department,
        department_id,
    )

    if department is None:

        raise HTTPException(
            status_code=400,
            detail="Department not found.",
        )

    if not department.is_active:

        raise HTTPException(
            status_code=400,
            detail="Department is inactive.",
        )

    return department


@router.post(
    "/doctors",
    response_model=DoctorOut,
    status_code=status.HTTP_201_CREATED,
)
def create_doctor(
    payload: DoctorCreate,
    request: Request,
    db: Session = Depends(get_db),
):

    _require_active_department(
        db,
        payload.department_id,
    )

    doctor = Doctor(
        full_name=payload.full_name,
        specialization=payload.specialization,
        qualification=payload.qualification,
        registration_no=payload.registration_no,
        phone=payload.phone,
        consultation_fee=payload.consultation_fee,
        department_id=payload.department_id,
        status=payload.status,
        is_active=payload.is_active,
    )

    doctor.schedules = [
        DoctorSchedule(
            day_of_week=schedule.day_of_week,
            start_time=schedule.start_time,
            end_time=schedule.end_time,
            notes=schedule.notes,
        )
        for schedule in payload.schedules
    ]

    db.add(doctor)
    db.flush()

    log_audit(
        db,
        action="DOCTOR_CREATED",
        entity_type="doctor",
        entity_id=doctor.id,
        details=f"Added {doctor.full_name}",
        request=request,
    )

    db.commit()

    return _serialize_doctor(
        _load_doctor(db, doctor.id)
    )


@router.put(
    "/doctors/{doctor_id}",
    response_model=DoctorOut,
)
def update_doctor(
    doctor_id: int,
    payload: DoctorUpdate,
    request: Request,
    db: Session = Depends(get_db),
):

    doctor = _load_doctor(db, doctor_id)

    update_data = payload.model_dump(
        exclude_unset=True,
        exclude={"schedules"},
    )

    if "department_id" in update_data:

        _require_active_department(
            db,
            update_data["department_id"],
        )

    for key, value in update_data.items():

        setattr(doctor, key, value)

    if payload.schedules is not None:

        doctor.schedules.clear()

        db.flush()

        doctor.schedules.extend(
            DoctorSchedule(
                day_of_week=schedule.day_of_week,
                start_time=schedule.start_time,
                end_time=schedule.end_time,
                notes=schedule.notes,
            )
            for schedule in payload.schedules
        )

    log_audit(
        db,
        action="DOCTOR_UPDATED",
        entity_type="doctor",
        entity_id=doctor.id,
        details=f"Updated {doctor.full_name}",
        request=request,
    )

    db.commit()

    return _serialize_doctor(
        _load_doctor(db, doctor_id)
    )    


@router.patch(
    "/doctors/{doctor_id}/status",
    response_model=DoctorOut,
)
def update_doctor_status(
    doctor_id: int,
    payload: DoctorStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
):

    doctor = _load_doctor(db, doctor_id)

    old_status = doctor.status

    if old_status == payload.status:
        return _serialize_doctor(doctor)

    doctor.status = payload.status

    log_audit(
        db,
        action="DOCTOR_STATUS_CHANGED",
        entity_type="doctor",
        entity_id=doctor.id,
        details=(
            f"{doctor.full_name}: "
            f"{old_status} -> {payload.status}"
        ),
        request=request,
    )

    db.commit()

    return _serialize_doctor(
        _load_doctor(db, doctor_id)
    )