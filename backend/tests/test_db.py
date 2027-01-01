from sqlalchemy import inspect, select, text

from app.core.database import SessionLocal, engine
from app.models.models import Department, Ward


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        )

        assert result.scalar() == 1


def test_database_schema():

    inspector = inspect(engine)

    tables = set(inspector.get_table_names())

    expected_tables = {
        "app_settings",
        "departments",
        "doctors",
        "doctor_schedules",
        "wards",
        "beds",
        "patients",
        "admissions",
        "patient_movements",
        "audit_logs",
        "alembic_version",
    }

    assert expected_tables.issubset(tables)


def test_departments_seeded():

    with SessionLocal() as db:

        departments = db.scalars(
            select(Department)
        ).all()

        assert len(departments) >= 6


def test_wards_seeded():

    with SessionLocal() as db:

        wards = db.scalars(
            select(Ward)
        ).all()

        assert len(wards) >= 4