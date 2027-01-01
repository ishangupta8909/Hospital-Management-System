from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AppSetting(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clinic_name: Mapped[str] = mapped_column(String(200), nullable=False)
    clinic_address: Mapped[str] = mapped_column(Text, nullable=False, default="")
    clinic_phone: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    clinic_email: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    clinic_reg_no: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    consent_text: Mapped[str] = mapped_column(Text, nullable=False)
    consent_version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1.0")
    patient_id_prefix: Mapped[str] = mapped_column(String(15), nullable=False, default="CLN")
    admission_id_prefix: Mapped[str] = mapped_column(String(15), nullable=False, default="ADM")
    staff_password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    doctors: Mapped[list[Doctor]] = relationship(back_populates="department")


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    specialization: Mapped[str] = mapped_column(String(160), nullable=False)
    qualification: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    registration_no: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    consultation_fee: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Available"
    )  # Available | In Consultation | On Leave
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    department: Mapped[Department] = relationship(back_populates="doctors")
    schedules: Mapped[list[DoctorSchedule]] = relationship(
        back_populates="doctor",
        cascade="all, delete-orphan",
        order_by="DoctorSchedule.day_of_week, DoctorSchedule.start_time",
    )


class DoctorSchedule(Base):
    __tablename__ = "doctor_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Mon .. 6=Sun
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)  # HH:MM
    end_time: Mapped[str] = mapped_column(String(10), nullable=False)  # HH:MM
    notes: Mapped[str] = mapped_column(String(120), nullable=False, default="")

    doctor: Mapped[Doctor] = relationship(back_populates="schedules")


class Ward(Base):
    __tablename__ = "wards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ward_type: Mapped[str] = mapped_column(String(60), nullable=False, default="General")
    floor: Mapped[str] = mapped_column(String(40), nullable=False, default="Ground")
    daily_rate: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    beds: Mapped[list[Bed]] = relationship(
        back_populates="ward",
        cascade="all, delete-orphan",
        order_by="Bed.room_no, Bed.bed_label",
    )


class Bed(Base):
    __tablename__ = "beds"
    __table_args__ = (
        UniqueConstraint("ward_id", "room_no", "bed_label", name="uq_ward_room_bed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ward_id: Mapped[int] = mapped_column(ForeignKey("wards.id", ondelete="CASCADE"), nullable=False, index=True)
    room_no: Mapped[str] = mapped_column(String(40), nullable=False)
    bed_label: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Available"
    )  # Available | Occupied
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    ward: Mapped[Ward] = relationship(back_populates="beds")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uhid: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    date_of_birth: Mapped[str | None] = mapped_column(String(20), nullable=True)  # YYYY-MM-DD
    age_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str] = mapped_column(String(30), nullable=False)
    blood_group: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    phone: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(140), nullable=False, default="")
    address: Mapped[str] = mapped_column(Text, nullable=False)
    emergency_contact_name: Mapped[str] = mapped_column(String(160), nullable=False)
    emergency_contact_relation: Mapped[str] = mapped_column(String(60), nullable=False)
    emergency_contact_phone: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    admissions: Mapped[list[Admission]] = relationship(back_populates="patient")


class Admission(Base):
    __tablename__ = "admissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admission_no: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)

    preferred_doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True)
    attending_doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True)
    preferred_ward_id: Mapped[int | None] = mapped_column(ForeignKey("wards.id"), nullable=True)
    bed_id: Mapped[int | None] = mapped_column(ForeignKey("beds.id"), nullable=True)

    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Pending", index=True
    )  # Pending | Admitted | Discharged | Rejected | Cancelled

    reason_for_visit: Mapped[str] = mapped_column(Text, nullable=False)
    allergies: Mapped[str] = mapped_column(Text, nullable=False, default="None reported")
    medical_history: Mapped[str] = mapped_column(Text, nullable=False, default="None reported")
    current_medications: Mapped[str] = mapped_column(Text, nullable=False, default="None reported")

    signer_name: Mapped[str] = mapped_column(String(160), nullable=False)
    signer_relation: Mapped[str] = mapped_column(String(60), nullable=False, default="Self")
    consent_version: Mapped[str] = mapped_column(String(30), nullable=False, default="v1.0")
    consent_accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    admitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    discharged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    staff_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # Discharge summary fields
    final_diagnosis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    treatment_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    discharge_medications: Mapped[str] = mapped_column(Text, nullable=False, default="")
    follow_up_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    follow_up_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    condition_at_discharge: Mapped[str] = mapped_column(String(80), nullable=False, default="")

    patient: Mapped[Patient] = relationship(back_populates="admissions")
    preferred_doctor: Mapped[Doctor | None] = relationship(foreign_keys=[preferred_doctor_id])
    attending_doctor: Mapped[Doctor | None] = relationship(foreign_keys=[attending_doctor_id])
    preferred_ward: Mapped[Ward | None] = relationship(foreign_keys=[preferred_ward_id])
    bed: Mapped[Bed | None] = relationship(foreign_keys=[bed_id])
    movements: Mapped[list[PatientMovement]] = relationship(
        back_populates="admission",
        cascade="all, delete-orphan",
        order_by="PatientMovement.event_time.desc(), PatientMovement.id.desc()",
    )
class PatientMovement(Base):
    __tablename__ = "patient_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admission_id: Mapped[int] = mapped_column(ForeignKey("admissions.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(
        String(40), nullable=False
    )  # Check-In | Admitted | Temp Out | Returned | Discharged | Rejected
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    from_bed_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    to_bed_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    admission: Mapped[Admission] = relationship(back_populates="movements")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    user_agent: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
