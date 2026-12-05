"""Add verification workflow fields to companies and recruiter_profiles

Revision ID: e4a1b2c3d4e5
Revises: d3f6a8c1e2b4
Create Date: 2026-12-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e4a1b2c3d4e5"
down_revision: Union[str, None] = "d3f6a8c1e2b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "companies",
        sa.Column(
            "verification_status",
            sa.String(length=30),
            nullable=False,
            server_default="NOT_SUBMITTED",
        ),
    )
    op.add_column(
        "companies",
        sa.Column("verification_submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "companies",
        sa.Column("rejection_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "companies",
        sa.Column("info_request_message", sa.Text(), nullable=True),
    )
    op.add_column(
        "companies",
        sa.Column("verification_evidence_url", sa.String(length=500), nullable=True),
    )
    op.create_index(
        "ix_companies_verification_status",
        "companies",
        ["verification_status"],
        unique=False,
    )

    op.add_column(
        "recruiter_profiles",
        sa.Column(
            "verification_status",
            sa.String(length=30),
            nullable=False,
            server_default="NOT_SUBMITTED",
        ),
    )
    op.add_column(
        "recruiter_profiles",
        sa.Column("verification_submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "recruiter_profiles",
        sa.Column("rejection_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "recruiter_profiles",
        sa.Column("info_request_message", sa.Text(), nullable=True),
    )
    op.add_column(
        "recruiter_profiles",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "recruiter_profiles",
        sa.Column("reviewed_by_user_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_recruiter_profiles_reviewed_by_user_id_users",
        "recruiter_profiles",
        "users",
        ["reviewed_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_recruiter_profiles_verification_status",
        "recruiter_profiles",
        ["verification_status"],
        unique=False,
    )
    op.create_index(
        "ix_recruiter_profiles_company_id",
        "recruiter_profiles",
        ["company_id"],
        unique=False,
    )

    # Backfill existing verified/approved records
    op.execute(
        "UPDATE companies SET verification_status = 'APPROVED' WHERE is_verified = true"
    )
    op.execute(
        "UPDATE recruiter_profiles SET verification_status = 'APPROVED' WHERE is_approved = true"
    )


def downgrade() -> None:
    op.drop_index("ix_recruiter_profiles_company_id", table_name="recruiter_profiles")
    op.drop_index("ix_recruiter_profiles_verification_status", table_name="recruiter_profiles")
    op.drop_constraint(
        "fk_recruiter_profiles_reviewed_by_user_id_users",
        "recruiter_profiles",
        type_="foreignkey",
    )
    op.drop_column("recruiter_profiles", "reviewed_by_user_id")
    op.drop_column("recruiter_profiles", "reviewed_at")
    op.drop_column("recruiter_profiles", "info_request_message")
    op.drop_column("recruiter_profiles", "rejection_reason")
    op.drop_column("recruiter_profiles", "verification_submitted_at")
    op.drop_column("recruiter_profiles", "verification_status")

    op.drop_index("ix_companies_verification_status", table_name="companies")
    op.drop_column("companies", "verification_evidence_url")
    op.drop_column("companies", "info_request_message")
    op.drop_column("companies", "rejection_reason")
    op.drop_column("companies", "verification_submitted_at")
    op.drop_column("companies", "verification_status")
