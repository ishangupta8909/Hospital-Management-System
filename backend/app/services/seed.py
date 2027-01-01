from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.models import AppSetting, Bed, Department, Doctor, DoctorSchedule, Ward

DEFAULT_CONSENT_TEXT = (
    "I hereby declare that the information provided in this admission form is accurate to the best of my knowledge. "
    "I give consent to the clinic and its attending medical team to carry out necessary clinical examination, "
    "diagnostic investigations, nursing care, and standard medical treatment. I acknowledge that my personal and "
    "medical information will be stored confidentially by the clinic for treatment, safety, and statutory record-keeping. "
    "In case of an emergency, I authorize the clinic to contact the emergency contact listed in this form."
)


def seed_initial_data(db: Session) -> None:
    """Idempotently seed clinic settings, departments, sample doctors, wards, and beds on first boot."""
    existing_settings = db.scalar(select(AppSetting.id).limit(1))
    if existing_settings is None:
        db.add(
            AppSetting(
                clinic_name=settings.clinic_name,
                clinic_address=settings.clinic_address,
                clinic_phone=settings.clinic_phone,
                clinic_email=settings.clinic_email,
                clinic_reg_no=settings.clinic_reg_no,
                consent_text=DEFAULT_CONSENT_TEXT,
                consent_version="v1.0",
                patient_id_prefix=settings.clinic_id_prefix,
                admission_id_prefix=settings.admission_id_prefix,
                staff_password_hash=hash_password(settings.initial_staff_password),
            )
        )
        db.flush()

    if db.scalar(select(Department).order_by(Department.id).limit(1)) is None:
        dept_names = [
            "General Medicine",
            "Pediatrics",
            "Gynecology & Obstetrics",
            "Orthopedics",
            "General Surgery",
            "Diagnostic Medicine",
        ]
        dept_map: dict[str, Department] = {}
        for name in dept_names:
            d = Department(name=name, is_active=True)
            db.add(d)
            dept_map[name] = d
        db.flush()

        sample_doctors = [
            {
                "full_name": "Dr. Ananya Sharma",
                "specialization": "Internal Medicine",
                "qualification": "MBBS, MD (Medicine)",
                "registration_no": "MCI-48210",
                "phone": "+91 98100 11101",
                "fee": Decimal("600.00"),
                "dept": "General Medicine",
                "status": "Available",
                "days": [0, 1, 2, 3, 4, 5],
                "shifts": [("09:30", "13:00", "Morning OPD"), ("17:00", "20:00", "Evening OPD")],
            },
            {
                "full_name": "Dr. Rajesh Menon",
                "specialization": "Pediatrician",
                "qualification": "MBBS, DCH, MD (Pediatrics)",
                "registration_no": "MCI-51904",
                "phone": "+91 98100 11102",
                "fee": Decimal("700.00"),
                "dept": "Pediatrics",
                "status": "Available",
                "days": [0, 1, 2, 3, 4, 5],
                "shifts": [("10:00", "14:00", "OPD & Vaccinations")],
            },
            {
                "full_name": "Dr. Priya Nair",
                "specialization": "Obstetrician & Gynecologist",
                "qualification": "MBBS, MS (OBG)",
                "registration_no": "MCI-46732",
                "phone": "+91 98100 11103",
                "fee": Decimal("800.00"),
                "dept": "Gynecology & Obstetrics",
                "status": "In Consultation",
                "days": [0, 2, 4, 5],
                "shifts": [("11:00", "16:00", "Clinic Hours")],
            },
            {
                "full_name": "Dr. Vikram Patel",
                "specialization": "Orthopedic Surgeon",
                "qualification": "MBBS, MS (Ortho)",
                "registration_no": "MCI-49518",
                "phone": "+91 98100 11104",
                "fee": Decimal("750.00"),
                "dept": "Orthopedics",
                "status": "On Leave",
                "days": [1, 3, 5],
                "shifts": [("16:00", "20:00", "Evening Clinic")],
            },
        ]
        for doc_data in sample_doctors:
            doctor = Doctor(
                full_name=doc_data["full_name"],
                specialization=doc_data["specialization"],
                qualification=doc_data["qualification"],
                registration_no=doc_data["registration_no"],
                phone=doc_data["phone"],
                consultation_fee=doc_data["fee"],
                department_id=dept_map[doc_data["dept"]].id,
                status=doc_data["status"],
                is_active=True,
            )
            db.add(doctor)
            db.flush()
            for day in doc_data["days"]:
                for start, end, notes in doc_data["shifts"]:
                    db.add(
                        DoctorSchedule(
                            doctor_id=doctor.id,
                            day_of_week=day,
                            start_time=start,
                            end_time=end,
                            notes=notes,
                        )
                    )

    if db.scalar(select(Ward.id).limit(1)) is None:
        wards_spec = [
            ("General Ward", "General", "Ground Floor", Decimal("1500.00"), [("G-Hall", f"G{i}") for i in range(1, 7)]),
            (
                "Semi-Private Ward",
                "Semi-Private",
                "1st Floor",
                Decimal("3000.00"),
                [("101", "A"), ("101", "B"), ("102", "A"), ("102", "B")],
            ),
            (
                "Private Rooms",
                "Private",
                "2nd Floor",
                Decimal("5000.00"),
                [("201", "Single"), ("202", "Single"), ("203", "Single")],
            ),
            (
                "Observation / ICU",
                "ICU",
                "1st Floor",
                Decimal("8000.00"),
                [("ICU", "I1"), ("ICU", "I2")],
            ),
        ]
        for name, wtype, floor, rate, beds_list in wards_spec:
            ward = Ward(name=name, ward_type=wtype, floor=floor, daily_rate=rate, is_active=True)
            db.add(ward)
            db.flush()
            for room_no, label in beds_list:
                db.add(Bed(ward_id=ward.id, room_no=room_no, bed_label=label, status="Available", is_active=True))

    db.commit()
