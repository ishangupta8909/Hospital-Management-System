from __future__ import annotations

from decimal import Decimal
from datetime import datetime
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

DoctorStatus = Literal[
    "Available",
    "In Consultation",
    "On Leave",
]
AdmissionStatus = Literal[
    "Pending",
    "Admitted",
    "Discharged",
    "Rejected",
    "Cancelled",
]
PatientPresence = Literal[
    "In Ward",
    "Temporarily Out",
]

MovementAction = Literal[
    "Temp Out",
    "Returned",
]

class LoginRequest(BaseModel):

    password: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )


class DepartmentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool


class DoctorScheduleBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    day_of_week: int = Field(..., ge=0, le=6)

    start_time: str = Field(
        ...,
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$",
    )

    end_time: str = Field(
        ...,
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$",
    )

    notes: str = Field(default="", max_length=120)

    @model_validator(mode="after")
    def validate_time_range(self) -> Self:

        if self.start_time >= self.end_time:

            raise ValueError(
                "End time must be after start time."
            )

        return self


class DoctorScheduleOut(DoctorScheduleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


def validate_schedule_slots(
    schedules: list[DoctorScheduleBase],
) -> list[DoctorScheduleBase]:

    sorted_slots = sorted(
        schedules,
        key=lambda s: (s.day_of_week, s.start_time),
    )

    for previous, current in zip(
        sorted_slots,
        sorted_slots[1:],
    ):

        if (
            previous.day_of_week == current.day_of_week
            and current.start_time < previous.end_time
        ):

            raise ValueError(
                "Doctor schedules cannot overlap on the same day."
            )

    return schedules


# --- Doctors ---

class DoctorCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(
        ...,
        min_length=2,
        max_length=160,
    )

    specialization: str = Field(
        ...,
        min_length=2,
        max_length=160,
    )

    qualification: str = Field(
        default="",
        max_length=160,
    )

    registration_no: str = Field(
        default="",
        max_length=80,
    )

    phone: str = Field(
        default="",
        max_length=40,
    )

    consultation_fee: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    department_id: int = Field(..., ge=1)

    status: DoctorStatus = "Available"

    is_active: bool = True

    schedules: list[DoctorScheduleBase] = Field(
        default_factory=list,
    )

    @field_validator("schedules")
    @classmethod
    def validate_schedules(
        cls,
        value: list[DoctorScheduleBase],
    ) -> list[DoctorScheduleBase]:

        return validate_schedule_slots(value)


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    specialization: str
    qualification: str
    registration_no: str
    phone: str
    consultation_fee: Decimal | None
    department_id: int
    department_name: str = ""
    status: str
    is_active: bool

    schedules: list[DoctorScheduleOut] = Field(
        default_factory=list,
    )


class ChangePasswordRequest(BaseModel):

    current_password: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=72,
    )

    @field_validator("new_password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:

        if len(value.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 UTF-8 bytes."
            )

        return value


class AuthStatusResponse(BaseModel):

    authenticated: bool

    role: str = "staff"

    clinic_name: str


class DoctorUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=160,
    )

    specialization: str | None = Field(
        default=None,
        min_length=2,
        max_length=160,
    )

    qualification: str | None = Field(
        default=None,
        max_length=160,
    )

    registration_no: str | None = Field(
        default=None,
        max_length=80,
    )

    phone: str | None = Field(
        default=None,
        max_length=40,
    )

    consultation_fee: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    department_id: int | None = Field(
        default=None,
        ge=1,
    )

    status: DoctorStatus | None = None

    is_active: bool | None = None

    schedules: list[DoctorScheduleBase] | None = None

    @field_validator("schedules")
    @classmethod
    def validate_schedules(
        cls,
        value: list[DoctorScheduleBase] | None,
    ) -> list[DoctorScheduleBase] | None:

        if value is not None:
            return validate_schedule_slots(value)

        return value

    @model_validator(mode="after")
    def reject_invalid_nulls(self) -> Self:

        for field in self.model_fields_set:

            if field == "consultation_fee":
                continue

            if getattr(self, field) is None:
                raise ValueError(
                    f"{field} cannot be null."
                )

        return self


class DoctorStatusUpdate(BaseModel):

    status: DoctorStatus

# --- Wards & Beds ---

class BedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ward_id: int
    ward_name: str = ""
    room_no: str
    bed_label: str
    status: str
    is_active: bool

    current_admission_id: int | None = None
    current_patient_name: str | None = None


class WardCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(
        ...,
        min_length=2,
        max_length=120,
    )

    ward_type: str = Field(
        default="General",
        min_length=1,
        max_length=60,
    )

    floor: str = Field(
        default="Ground",
        min_length=1,
        max_length=40,
    )

    daily_rate: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )


class WardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ward_type: str
    floor: str
    daily_rate: Decimal | None
    is_active: bool

    beds: list[BedOut] = Field(default_factory=list)

class BedCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    ward_id: int = Field(..., ge=1)

    room_no: str = Field(
        ...,
        min_length=1,
        max_length=40,
    )

    bed_label: str = Field(
        ...,
        min_length=1,
        max_length=40,
    )

# --- Public Admission ---

class PublicDoctorOut(BaseModel):
    id: int
    full_name: str
    specialization: str
    qualification: str
    department_id: int
    department_name: str
    status: str
    consultation_fee: Decimal | None
    schedules: list[DoctorScheduleOut]


class PublicWardOut(BaseModel):
    id: int
    name: str
    ward_type: str
    floor: str
    daily_rate: Decimal | None
    available_beds: int


class PublicMetadataOut(BaseModel):
    clinic_name: str
    clinic_address: str
    clinic_phone: str
    clinic_email: str
    consent_text: str
    consent_version: str
    doctors: list[PublicDoctorOut]
    wards: list[PublicWardOut]


class PublicAdmissionReceiptOut(BaseModel):
    admission_no: str
    uhid: str
    patient_name: str
    status: str
    submitted_at: datetime
    message: str

# --- Admission Management ---

class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uhid: str
    full_name: str
    date_of_birth: str | None
    age_years: int | None
    gender: str
    blood_group: str
    phone: str
    email: str
    address: str
    emergency_contact_name: str
    emergency_contact_relation: str
    emergency_contact_phone: str


class MovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    admission_id: int
    event_type: str
    event_time: datetime
    from_bed_label: str | None
    to_bed_label: str | None
    notes: str


class AdmissionSummaryOut(BaseModel):
    id: int
    admission_no: str
    uhid: str
    patient_name: str
    patient_phone: str
    status: AdmissionStatus
    presence_status: PatientPresence | None

    attending_doctor_name: str | None
    preferred_doctor_name: str | None

    bed_label: str | None
    ward_name: str | None
    preferred_ward_name: str | None

    reason_for_visit: str

    submitted_at: datetime
    admitted_at: datetime | None
    discharged_at: datetime | None


class AdmissionDetailOut(BaseModel):
    id: int
    admission_no: str
    status: AdmissionStatus
    presence_status: PatientPresence | None

    patient: PatientOut

    preferred_doctor_id: int | None
    preferred_doctor_name: str | None

    attending_doctor_id: int | None
    attending_doctor_name: str | None

    preferred_ward_id: int | None
    preferred_ward_name: str | None

    bed_id: int | None
    bed_label: str | None
    room_no: str | None
    ward_name: str | None

    reason_for_visit: str
    allergies: str
    medical_history: str
    current_medications: str

    signer_name: str
    signer_relation: str
    consent_version: str
    consent_accepted_at: datetime

    submitted_at: datetime
    admitted_at: datetime | None
    discharged_at: datetime | None

    staff_notes: str

    movements: list[MovementOut]


class ApproveAdmissionRequest(BaseModel):
    attending_doctor_id: int = Field(
        ..., ge=1, le=2147483647
    )

    bed_id: int = Field(
        ..., ge=1, le=2147483647
    )

    staff_notes: str = Field(
        default="",
        max_length=2000,
    )


class RejectAdmissionRequest(BaseModel):
    reason: str = Field(
        ...,
        min_length=2,
        max_length=1000,
    )


class CreateMovementRequest(BaseModel):
    event_type: MovementAction

    notes: str = Field(
        default="",
        max_length=1000,
    )

# --- Hospital Dashboard ---

class DashboardMetricsOut(BaseModel):

    patients_total: int

    doctors_available: int
    doctors_total: int

    beds_available: int
    beds_occupied: int
    beds_total: int
    bed_occupancy_pct: float

    pending_admissions: int
    currently_admitted: int
    temporarily_out: int

    today_checkins: int


class DashboardPendingAdmissionOut(BaseModel):

    id: int
    admission_no: str
    patient_name: str
    submitted_at: datetime


class DashboardDoctorOut(BaseModel):

    id: int
    full_name: str
    specialization: str
    department_name: str
    status: DoctorStatus


class DashboardMovementOut(BaseModel):

    id: int
    admission_id: int
    admission_no: str
    patient_name: str
    event_type: str
    event_time: datetime


class DashboardSummaryOut(DashboardMetricsOut):

    pending_preview: list[DashboardPendingAdmissionOut]

    available_doctors: list[DashboardDoctorOut]

    recent_movements: list[DashboardMovementOut]