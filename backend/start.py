#!/usr/bin/env python3

from __future__ import annotations

import os
import sys
import time

import pyodbc

from alembic import command
from alembic.config import Config

from app.core.config import settings


def ensure_mssql_database() -> None:

    master_conn_str = (
        f"DRIVER={{{settings.db_driver}}};"
        f"SERVER={settings.db_host},{settings.db_port};"
        "DATABASE=master;"
        f"UID={settings.db_user};"
        f"PWD={settings.sa_password};"
        f"TrustServerCertificate="
        f"{settings.db_trust_server_certificate};"
        "Encrypt=yes;"
    )

    db_name = settings.db_name

    if not db_name or len(db_name) > 128:
        raise ValueError("Invalid database name.")

    quoted_name = "[" + db_name.replace("]", "]]") + "]"

    for attempt in range(1, 31):
        conn = None

        try:
            conn = pyodbc.connect(
                master_conn_str,
                autocommit=True,
                timeout=5,
            )

            cursor = conn.cursor()

            cursor.execute(
                "SELECT DB_ID(?)",
                db_name,
            )

            if cursor.fetchone()[0] is None:
                cursor.execute(
                    f"CREATE DATABASE {quoted_name}"
                )

            cursor.close()

            print(
                f"[start] Database '{db_name}' is ready.",
                flush=True,
            )

            return

        except pyodbc.Error as exc:
            print(
                f"[start] Waiting for SQL Server "
                f"({attempt}/30): {exc}",
                flush=True,
            )

            time.sleep(2)

        finally:
            if conn is not None:
                conn.close()

    print(
        "[start] Could not connect to SQL Server.",
        file=sys.stderr,
        flush=True,
    )

    sys.exit(1)


def run_migrations() -> None:
    cfg = Config("alembic.ini")

    command.upgrade(cfg, "head")

    print(
        "[start] Alembic migrations complete.",
        flush=True,
    )


if __name__ == "__main__":

    ensure_mssql_database()

    run_migrations()

    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--proxy-headers",
        ],
    )