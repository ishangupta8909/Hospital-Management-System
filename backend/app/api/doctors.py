from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    status,
)

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_staff
from app.core.database import get_db
from app.models.models import Department

from app.schemas.schemas import (
    DepartmentCreate,
    DepartmentOut,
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