from __future__ import annotations

from datetime import date, datetime, timezone

from email_validator import EmailNotValidError, validate_email

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Request,
    status,
)

from sqlalchemy import func, select, true
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_app_setting
from app.core.config import settings
from app.core.database import get_db
from app.core.security import rate_limiter

from app.models.models import (
    Admission,
    AppSetting,
    Bed,
    Doctor,
    Patient,
    PatientMovement,
    Ward,
)

from app.schemas.schemas import (
    DoctorScheduleOut,
    PublicAdmissionReceiptOut,
    PublicDoctorOut,
    PublicMetadataOut,
    PublicWardOut,
)

from app.services.audit import log_audit
from app.services.ids import (
    generate_admission_no,
    generate_uhid,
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


def _client_ip(request: Request) -> str:
    return (
        request.client.host
        if request.client
        else "unknown"
    )


def _parse_optional_id(
    value: str,
    field_name: str,
) -> int | None:

    if not value.strip():
        return None

    try:
        parsed_id = int(value.strip())

        if not 1 <= parsed_id <= 2147483647:
            raise ValueError

        return parsed_id

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name} selection.",
        ) from exc


def _parse_age(value: str) -> int | None:

    if not value.strip():
        return None

    try:
        age = int(value.strip())

        if not 0 <= age <= 130:
            raise ValueError

        return age

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Age must be between 0 and 130.",
        ) from exc


def _parse_date_of_birth(
    value: str,
) -> date | None:

    if not value.strip():
        return None

    try:
        dob = date.fromisoformat(value.strip())
        today = datetime.now(timezone.utc).date()

        if dob > today:
            raise ValueError

        return dob

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid date of birth.",
        ) from exc


@router.post(
    "/admissions",
    response_model=PublicAdmissionReceiptOut,
    status_code=status.HTTP_201_CREATED,
)
def submit_public_admission(
    request: Request,
    full_name: str = Form(
        ..., min_length=2, max_length=180
    ),
    date_of_birth: str = Form("", max_length=20),
    age_years: str = Form("", max_length=3),
    gender: str = Form(
        ..., min_length=1, max_length=30
    ),
    blood_group: str = Form("", max_length=10),
    phone: str = Form(
        ..., min_length=6, max_length=40
    ),
    email: str = Form("", max_length=140),
    address: str = Form(
        ..., min_length=5, max_length=1000
    ),
    emergency_contact_name: str = Form(
        ..., min_length=2, max_length=160
    ),
    emergency_contact_relation: str = Form(
        ..., min_length=2, max_length=60
    ),
    emergency_contact_phone: str = Form(
        ..., min_length=6, max_length=40
    ),
    reason_for_visit: str = Form(
        ..., min_length=3, max_length=2000
    ),
    allergies: str = Form(
        "", max_length=2000
    ),
    medical_history: str = Form(
        "", max_length=4000
    ),
    current_medications: str = Form(
        "", max_length=4000
    ),
    preferred_doctor_id: str = Form(
        "", max_length=10
    ),
    preferred_ward_id: str = Form(
        "", max_length=10
    ),
    signer_name: str = Form(
        ..., min_length=2, max_length=160
    ),
    signer_relation: str = Form(
        "Self", max_length=60
    ),
    consent_accepted: bool = Form(False),
    consent_version: str = Form(
        ..., max_length=30
    ),
    db: Session = Depends(get_db),
    setting: AppSetting = Depends(get_app_setting),
):

    # 1. Apply public admission rate limiting

    rate_limiter.check(
        f"admit:{_client_ip(request)}",
        settings.public_admit_rate_limit_max,
        settings.public_admit_rate_limit_window_sec,
    )

    # 2. Validate consent

    if not consent_accepted:
        raise HTTPException(
            status_code=400,
            detail=(
                "Please accept the consent declaration "
                "before submitting."
            ),
        )

    if consent_version != setting.consent_version:
        raise HTTPException(
            status_code=409,
            detail=(
                "The consent declaration has changed. "
                "Please reload the form and review it again."
            ),
        )

    # 3. Validate required text fields after trimming

    required_fields = [
        (full_name, 2, "Patient name"),
        (phone, 6, "Phone number"),
        (address, 5, "Address"),
        (emergency_contact_name, 2, "Emergency contact"),
        (emergency_contact_relation, 2, "Relationship"),
        (emergency_contact_phone, 6, "Emergency phone"),
        (reason_for_visit, 3, "Reason for visit"),
        (signer_name, 2, "Signer name"),
    ]

    for value, minimum_length, label in required_fields:
        if len(value.strip()) < minimum_length:
            raise HTTPException(
                status_code=400,
                detail=f"{label} is invalid.",
            )

    # 4. Validate age and date of birth

    parsed_age = _parse_age(age_years)
    parsed_dob = _parse_date_of_birth(date_of_birth)

    if parsed_dob is not None:
        today = datetime.now(timezone.utc).date()

        calculated_age = (
            today.year
            - parsed_dob.year
            - (
                (today.month, today.day)
                < (parsed_dob.month, parsed_dob.day)
            )
        )

        if calculated_age > 130:
            raise HTTPException(
                status_code=400,
                detail="Invalid date of birth.",
            )

        if (
            parsed_age is not None
            and parsed_age != calculated_age
        ):
            raise HTTPException(
                status_code=400,
                detail="Age and date of birth do not match.",
            )

        parsed_age = calculated_age

    if gender.strip() not in {"Male", "Female", "Other"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid gender selection.",
        )

    if blood_group.strip() not in {
        "", "A+", "A-", "B+", "B-",
        "AB+", "AB-", "O+", "O-",
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid blood group.",
        )

    # 5. Validate email, if supplied

    normalized_email = email.strip()

    if normalized_email:
        try:
            normalized_email = validate_email(
                normalized_email,
                check_deliverability=False,
            ).normalized

            if len(normalized_email) > 140:
                raise EmailNotValidError("Email too long.")

        except EmailNotValidError as exc:
            raise HTTPException(
                status_code=400,
                detail="Invalid email address.",
            ) from exc

    # 6. Validate preferred doctor

    pref_doc_id = _parse_optional_id(
        preferred_doctor_id,
        "doctor",
    )

    if pref_doc_id is not None:
        doctor = db.get(Doctor, pref_doc_id)

        if doctor is None or not doctor.is_active:
            raise HTTPException(
                status_code=400,
                detail="Selected doctor is unavailable.",
            )

    # 7. Validate preferred ward

    pref_ward_id = _parse_optional_id(
        preferred_ward_id,
        "ward",
    )

    if pref_ward_id is not None:
        ward = db.get(Ward, pref_ward_id)

        if ward is None or not ward.is_active:
            raise HTTPException(
                status_code=400,
                detail="Selected ward is unavailable.",
            )

    # 8. Generate identifiers

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    uhid = generate_uhid(db, setting)

    admission_no = generate_admission_no(
        db,
        setting,
    )

    try:
        # 9. Create patient record

        patient = Patient(
            uhid=uhid,
            full_name=full_name.strip(),
            date_of_birth=(
                parsed_dob.isoformat()
                if parsed_dob
                else None
            ),
            age_years=parsed_age,
            gender=gender.strip(),
            blood_group=blood_group.strip(),
            phone=phone.strip(),
            email=normalized_email,
            address=address.strip(),
            emergency_contact_name=(
                emergency_contact_name.strip()
            ),
            emergency_contact_relation=(
                emergency_contact_relation.strip()
            ),
            emergency_contact_phone=(
                emergency_contact_phone.strip()
            ),
        )

        db.add(patient)
        db.flush()

        # 10. Create pending admission

        admission = Admission(
            admission_no=admission_no,
            patient_id=patient.id,
            preferred_doctor_id=pref_doc_id,
            preferred_ward_id=pref_ward_id,
            attending_doctor_id=None,
            bed_id=None,
            status="Pending",
            reason_for_visit=reason_for_visit.strip(),
            allergies=(
                allergies.strip()
                or "None reported"
            ),
            medical_history=(
                medical_history.strip()
                or "None reported"
            ),
            current_medications=(
                current_medications.strip()
                or "None reported"
            ),
            signer_name=signer_name.strip(),
            signer_relation=(
                signer_relation.strip()
                or "Self"
            ),
            consent_version=consent_version,
            consent_accepted_at=now,
            submitted_at=now,
        )

        db.add(admission)
        db.flush()

        # 11. Record initial check-in event

        movement = PatientMovement(
            admission_id=admission.id,
            event_type="Check-In",
            event_time=now,
            notes=(
                "Self-service admission form "
                "submitted by patient or guardian."
            ),
        )

        db.add(movement)

        # 12. Record audit activity

        log_audit(
            db,
            action="PUBLIC_ADMISSION_SUBMITTED",
            entity_type="admission",
            entity_id=admission.admission_no,
            details="New public admission request submitted.",
            request=request,
        )

        # 13. Prepare admission receipt

        receipt = PublicAdmissionReceiptOut(
            admission_no=admission.admission_no,
            uhid=patient.uhid,
            patient_name=patient.full_name,
            status=admission.status,
            submitted_at=now.replace(tzinfo=timezone.utc),
            message=(
                "Your admission form has been submitted "
                "successfully. Please keep your Reference "
                "Number and wait for reception staff to "
                "confirm your admission."
            ),
        )

        # 14. Commit all changes together

        db.commit()

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "Unable to complete admission due to a "
                "record conflict. Please try again."
            ),
        ) from exc

    except Exception:
        db.rollback()
        raise

    return receipt