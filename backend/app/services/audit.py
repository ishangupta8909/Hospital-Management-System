from __future__ import annotations

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.models import AuditLog


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | int = "",
    details: str = "",
    request: Request | None = None,
) -> None:

    ip_address = ""
    user_agent = ""

    if request is not None:

        ip_address = (
            request.client.host
            if request.client
            else ""
        )

        user_agent = (
            request.headers.get("user-agent") or ""
        )[:250]

    db.add(
        AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=details[:2000],
            ip_address=ip_address[:64],
            user_agent=user_agent,
        )
    )