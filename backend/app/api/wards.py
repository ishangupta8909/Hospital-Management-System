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
    Admission,
    Bed,
    Ward,
)

from app.schemas.schemas import (
    BedCreate,
    BedOut,
    WardCreate,
    WardOut,
)

from app.services.audit import log_audit


router = APIRouter(
    prefix="/api",
    tags=["wards"],
    dependencies=[Depends(require_staff)],
)


def _active_admission_by_bed(
    db: Session,
) -> dict[int, tuple[int, str]]:

    rows = db.scalars(
        select(Admission)
        .options(selectinload(Admission.patient))
        .where(
            Admission.status == "Admitted",
            Admission.bed_id.is_not(None),
        )
    ).all()

    return {
        admission.bed_id: (
            admission.id,
            admission.patient.full_name,
        )
        for admission in rows
        if admission.bed_id is not None
        and admission.patient is not None
    }


def _serialize_bed(
    bed: Bed,
    active_map: dict[int, tuple[int, str]],
) -> BedOut:

    occupancy = active_map.get(bed.id)

    return BedOut(
        id=bed.id,
        ward_id=bed.ward_id,
        ward_name=bed.ward.name if bed.ward else "",
        room_no=bed.room_no,
        bed_label=bed.bed_label,
        status="Occupied" if occupancy else bed.status,
        is_active=bed.is_active,

        current_admission_id=(
            occupancy[0] if occupancy else None
        ),

        current_patient_name=(
            occupancy[1] if occupancy else None
        ),
    )


@router.get(
    "/wards",
    response_model=list[WardOut],
)
def list_wards(
    db: Session = Depends(get_db),
):

    wards = db.scalars(
        select(Ward)
        .options(
            selectinload(Ward.beds)
            .selectinload(Bed.ward)
        )
        .where(Ward.is_active == true())
        .order_by(Ward.name)
    ).all()

    active_map = _active_admission_by_bed(db)

    return [
        WardOut(
            id=ward.id,
            name=ward.name,
            ward_type=ward.ward_type,
            floor=ward.floor,
            daily_rate=ward.daily_rate,
            is_active=ward.is_active,

            beds=[
                _serialize_bed(bed, active_map)
                for bed in ward.beds
                if bed.is_active
            ],
        )
        for ward in wards
    ]


@router.post(
    "/wards",
    response_model=WardOut,
    status_code=status.HTTP_201_CREATED,
)
def create_ward(
    payload: WardCreate,
    request: Request,
    db: Session = Depends(get_db),
):

    existing = db.scalar(
        select(Ward).where(
            Ward.name == payload.name
        )
    )

    if existing is not None:

        raise HTTPException(
            status_code=409,
            detail="A ward with this name already exists.",
        )

    ward = Ward(
        name=payload.name,
        ward_type=payload.ward_type,
        floor=payload.floor,
        daily_rate=payload.daily_rate,
        is_active=True,
    )

    try:

        db.add(ward)
        db.flush()

        log_audit(
            db,
            action="WARD_CREATED",
            entity_type="ward",
            entity_id=ward.id,
            details=ward.name,
            request=request,
        )

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Ward conflicts with an existing record.",
        ) from exc

    db.refresh(ward)

    return WardOut(
        id=ward.id,
        name=ward.name,
        ward_type=ward.ward_type,
        floor=ward.floor,
        daily_rate=ward.daily_rate,
        is_active=ward.is_active,
        beds=[],
    )


@router.get(
    "/beds",
    response_model=list[BedOut],
)
def list_beds(
    only_available: bool = False,
    db: Session = Depends(get_db),
):

    stmt = (
        select(Bed)
        .join(Bed.ward)
        .options(selectinload(Bed.ward))
        .where(
            Bed.is_active == true(),
            Ward.is_active == true(),
        )
    )

    if only_available:

        stmt = stmt.where(
            Bed.status == "Available"
        )

    rows = db.scalars(
        stmt.order_by(
            Bed.ward_id,
            Bed.room_no,
            Bed.bed_label,
        )
    ).all()

    active_map = _active_admission_by_bed(db)

    return [
        _serialize_bed(bed, active_map)
        for bed in rows
        if not only_available
        or bed.id not in active_map
    ]


@router.post(
    "/beds",
    response_model=BedOut,
    status_code=status.HTTP_201_CREATED,
)
def create_bed(
    payload: BedCreate,
    request: Request,
    db: Session = Depends(get_db),
):

    ward = db.get(
        Ward,
        payload.ward_id,
    )

    if ward is None:

        raise HTTPException(
            status_code=400,
            detail="Ward not found.",
        )

    if not ward.is_active:

        raise HTTPException(
            status_code=400,
            detail="Ward is inactive.",
        )

    existing = db.scalar(
        select(Bed).where(
            Bed.ward_id == payload.ward_id,
            Bed.room_no == payload.room_no,
            Bed.bed_label == payload.bed_label,
        )
    )

    if existing is not None:

        raise HTTPException(
            status_code=409,
            detail=(
                "This room and bed label "
                "already exist in the ward."
            ),
        )

    bed = Bed(
        ward_id=payload.ward_id,
        room_no=payload.room_no,
        bed_label=payload.bed_label,
        status="Available",
        is_active=True,
    )

    try:

        db.add(bed)
        db.flush()

        log_audit(
            db,
            action="BED_CREATED",
            entity_type="bed",
            entity_id=bed.id,
            details=(
                f"{ward.name} / "
                f"Room {bed.room_no} / "
                f"Bed {bed.bed_label}"
            ),
            request=request,
        )

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Bed conflicts with an existing record.",
        ) from exc

    db.refresh(bed)

    return _serialize_bed(bed, {})