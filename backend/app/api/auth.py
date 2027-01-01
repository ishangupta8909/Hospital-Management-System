from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)

from sqlalchemy.orm import Session

from app.api.deps import get_app_setting, require_staff
from app.core.config import settings
from app.core.database import get_db

from app.core.security import (
    create_staff_token,
    rate_limiter,
    verify_password,
)

from app.models.models import AppSetting

from app.schemas.schemas import (
    AuthStatusResponse,
    LoginRequest,
)

from app.services.audit import log_audit


router = APIRouter(
    prefix="/api/auth",
    tags=["auth"],
)


def _client_ip(request: Request) -> str:

    return (
        request.client.host
        if request.client
        else "unknown"
    )


@router.post(
    "/login",
    response_model=AuthStatusResponse,
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    setting: AppSetting = Depends(get_app_setting),
):

    ip = _client_ip(request)

    rate_limiter.check(
        f"login:{ip}",
        settings.login_rate_limit_max,
        settings.login_rate_limit_window_sec,
    )

    if not verify_password(
        payload.password,
        setting.staff_password_hash,
    ):

        log_audit(
            db,
            action="LOGIN_FAILED",
            entity_type="auth",
            details="Invalid staff password attempt",
            request=request,
        )

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect staff password.",
        )

    token = create_staff_token("staff")

    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )

    log_audit(
        db,
        action="LOGIN_SUCCESS",
        entity_type="auth",
        details="Staff session started",
        request=request,
    )

    db.commit()

    return AuthStatusResponse(
        authenticated=True,
        role="staff",
        clinic_name=setting.clinic_name,
    )


@router.post("/logout")
def logout(response: Response):

    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )

    return {"ok": True}


@router.get(
    "/me",
    response_model=AuthStatusResponse,
)
def me(
    _: dict = Depends(require_staff),
    setting: AppSetting = Depends(get_app_setting),
):

    return AuthStatusResponse(
        authenticated=True,
        role="staff",
        clinic_name=setting.clinic_name,
    )