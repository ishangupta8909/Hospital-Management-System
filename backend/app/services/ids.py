from __future__ import annotations

from datetime import datetime, timezone
from secrets import token_hex

from sqlalchemy.orm import Session

from app.models.models import AppSetting


def _current_year() -> int:
    return datetime.now(timezone.utc).year


def generate_uhid(
    db: Session,
    settings_row: AppSetting,
) -> str:
    prefix = settings_row.patient_id_prefix.upper()

    return (
        f"{prefix}-{_current_year()}-"
        f"{token_hex(8).upper()}"
    )


def generate_admission_no(
    db: Session,
    settings_row: AppSetting,
) -> str:
    prefix = settings_row.admission_id_prefix.upper()

    return (
        f"{prefix}-{_current_year()}-"
        f"{token_hex(8).upper()}"
    )