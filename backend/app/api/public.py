from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, true
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_app_setting
from app.core.database import get_db

from app.models.models import (
    Admission,
    AppSetting,
    Bed,
    Doctor,
    Ward,
)

from app.schemas.schemas import (
    DoctorScheduleOut,
    PublicDoctorOut,
    PublicMetadataOut,
    PublicWardOut,
)


router = APIRouter(
    prefix="/api/public",
    tags=["public"],
)


@router.get("/metadata", response_model=PublicMetadataOut)
def get_public_metadata(
    db: Session = Depends(get_db),
    setting: AppSetting = Depends(get_app_setting),
):
    doctors = db.scalars(
        select(Doctor)
        .options(
            selectinload(Doctor.department),
            selectinload(Doctor.schedules),
        )
        .where(Doctor.is_active == true())
        .order_by(Doctor.full_name)
    ).all()

    wards = db.scalars(
        select(Ward)
        .where(Ward.is_active == true())
        .order_by(Ward.name)
    ).all()

    occupied_bed_ids = select(Admission.bed_id).where(
        Admission.status == "Admitted",
        Admission.bed_id.is_not(None),
    )

    available_counts = dict(
        db.execute(
            select(
                Bed.ward_id,
                func.count(Bed.id),
            )
            .where(
                Bed.is_active == true(),
                Bed.status == "Available",
                Bed.id.not_in(occupied_bed_ids),
            )
            .group_by(Bed.ward_id)
        ).all()
    )

    return PublicMetadataOut(
        clinic_name=setting.clinic_name,
        clinic_address=setting.clinic_address,
        clinic_phone=setting.clinic_phone,
        clinic_email=setting.clinic_email,
        consent_text=setting.consent_text,
        consent_version=setting.consent_version,
        doctors=[
            PublicDoctorOut(
                id=d.id,
                full_name=d.full_name,
                specialization=d.specialization,
                qualification=d.qualification,
                department_id=d.department_id,
                department_name=(
                    d.department.name
                    if d.department
                    else ""
                ),
                status=d.status,
                consultation_fee=d.consultation_fee,
                schedules=[
                    DoctorScheduleOut.model_validate(s)
                    for s in d.schedules
                ],
            )
            for d in doctors
        ],
        wards=[
            PublicWardOut(
                id=w.id,
                name=w.name,
                ward_type=w.ward_type,
                floor=w.floor,
                daily_rate=w.daily_rate,
                available_beds=int(
                    available_counts.get(w.id, 0)
                ),
            )
            for w in wards
        ],
    )