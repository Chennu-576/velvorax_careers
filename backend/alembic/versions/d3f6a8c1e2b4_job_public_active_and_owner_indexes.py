"""Add job listing and ownership indexes

Revision ID: d3f6a8c1e2b4
Revises: c1d2e3f4a5b6
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d3f6a8c1e2b4"
down_revision: Union[str, None] = "c1d2e3f4a5b6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_jobs_public_active",
        "jobs",
        ["status", "application_deadline", "is_featured"],
        unique=False,
    )
    op.create_index(
        "ix_jobs_company_status",
        "jobs",
        ["company_id", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_jobs_company_status", table_name="jobs")
    op.drop_index("ix_jobs_public_active", table_name="jobs")
