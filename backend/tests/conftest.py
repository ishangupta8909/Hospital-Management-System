import pytest

from app.core.database import SessionLocal
from app.services.seed import seed_initial_data
from start import ensure_mssql_database, run_migrations


@pytest.fixture(scope="session", autouse=True)
def prepare_database():

    ensure_mssql_database()

    run_migrations()

    with SessionLocal() as db:
        seed_initial_data(db)

    yield