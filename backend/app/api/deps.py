from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_staff_token
from app.models.models import AppSetting


def get_app_setting(
    db: Session = Depends(get_db),
) -> AppSetting:

    row = db.scalar(
        select(AppSetting)
        .order_by(AppSetting.id)
        .limit(1)
    )

    if row is None:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Clinic settings are not initialized.",
        )

    return row


def require_staff(request: Request) -> dict:

    token = request.cookies.get(settings.cookie_name)

    if not token:

        auth_header = request.headers.get(
            "Authorization",
            "",
        )

        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()

    if not token:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Staff authentication required.",
        )

    return decode_staff_token(token)