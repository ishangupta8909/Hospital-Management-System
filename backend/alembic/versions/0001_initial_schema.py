"""Initial HMS schema (11 tables)

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-31
"""
from __future__ import annotations

from alembic import op

from app.core.database import Base
from app.models import models as _models  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
