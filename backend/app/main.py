from __future__ import annotations
from app.api import auth, doctors, wards, public,admissions, dashboard
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.services.seed import seed_initial_data


@asynccontextmanager
async def lifespan(_: FastAPI):

    db = SessionLocal()

    try:
        seed_initial_data(db)
    finally:
        db.close()

    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
    docs_url=(
        "/api/docs"
        if settings.app_env != "production"
        else None
    ),
    redoc_url=None,
    openapi_url=(
        "/api/openapi.json"
        if settings.app_env != "production"
        else None
    ),
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(
    request: Request,
    call_next,
):
    response = await call_next(request)

    response.headers.setdefault(
        "X-Content-Type-Options",
        "nosniff",
    )

    response.headers.setdefault(
        "X-Frame-Options",
        "SAMEORIGIN",
    )

    response.headers.setdefault(
        "Referrer-Policy",
        "strict-origin-when-cross-origin",
    )

    return response


@app.get("/api/health")
def health_check():

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected",
        }

    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "database": "disconnected",
            },
        )

app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(wards.router)
app.include_router(public.router)
app.include_router(admissions.router)
app.include_router(dashboard.router)