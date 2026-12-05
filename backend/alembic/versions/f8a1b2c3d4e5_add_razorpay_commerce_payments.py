"""Add Razorpay commerce transaction and credit ledger tables.

Revision ID: f8a1b2c3d4e5
Revises: e4a1b2c3d4e5
Create Date: 2026-12-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f8a1b2c3d4e5"
down_revision: Union[str, None] = "e4a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "commerce_payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column("purpose", sa.String(length=40), nullable=False),
        sa.Column("razorpay_order_id", sa.String(length=100), nullable=False),
        sa.Column("razorpay_payment_id", sa.String(length=100), nullable=True),
        sa.Column("amount_paise", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="INR", nullable=False),
        sa.Column("status", sa.String(length=30), server_default="CREATED", nullable=False),
        sa.Column("fulfillment_status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("credits", sa.Integer(), server_default="0", nullable=False),
        sa.Column("payment_method", sa.String(length=40), nullable=True),
        sa.Column("failure_code", sa.String(length=100), nullable=True),
        sa.Column("failure_description", sa.String(length=500), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount_paise > 0", name="ck_commerce_payments_amount_positive"),
        sa.CheckConstraint("credits >= 0", name="ck_commerce_payments_credits_nonnegative"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("razorpay_order_id"),
        sa.UniqueConstraint("razorpay_payment_id"),
    )
    op.create_index("ix_commerce_payments_user_id", "commerce_payments", ["user_id"])
    op.create_index("ix_commerce_payments_job_id", "commerce_payments", ["job_id"])
    op.create_index("ix_commerce_payments_purpose", "commerce_payments", ["purpose"])
    op.create_index("ix_commerce_payments_status", "commerce_payments", ["status"])
    op.create_index(
        "ix_commerce_payments_purpose_status",
        "commerce_payments",
        ["purpose", "status"],
    )
    op.create_index(
        "uq_commerce_payments_paid_job",
        "commerce_payments",
        ["job_id"],
        unique=True,
        postgresql_where=sa.text("status = 'CAPTURED' AND purpose = 'JOB_POSTING'"),
    )

    op.create_table(
        "candidate_credit_ledger",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("payment_id", sa.Integer(), nullable=True),
        sa.Column("application_id", sa.Integer(), nullable=True),
        sa.Column("entry_type", sa.String(length=20), nullable=False),
        sa.Column("credits_delta", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("credits_delta <> 0", name="ck_candidate_credit_ledger_nonzero"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["payment_id"], ["commerce_payments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("application_id", name="uq_candidate_credit_ledger_application"),
        sa.UniqueConstraint("payment_id", name="uq_candidate_credit_ledger_payment"),
    )
    op.create_index("ix_candidate_credit_ledger_candidate_id", "candidate_credit_ledger", ["candidate_id"])
    op.create_index(
        "ix_candidate_credit_ledger_candidate_created",
        "candidate_credit_ledger",
        ["candidate_id", "created_at"],
    )

    op.create_table(
        "razorpay_webhook_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(length=100), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("order_id", sa.String(length=100), nullable=True),
        sa.Column("payment_id", sa.String(length=100), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_razorpay_webhook_events_order_id", "razorpay_webhook_events", ["order_id"])
    op.create_index("ix_razorpay_webhook_events_payment_id", "razorpay_webhook_events", ["payment_id"])


def downgrade() -> None:
    op.drop_index("ix_razorpay_webhook_events_payment_id", table_name="razorpay_webhook_events")
    op.drop_index("ix_razorpay_webhook_events_order_id", table_name="razorpay_webhook_events")
    op.drop_table("razorpay_webhook_events")
    op.drop_index("ix_candidate_credit_ledger_candidate_created", table_name="candidate_credit_ledger")
    op.drop_index("ix_candidate_credit_ledger_candidate_id", table_name="candidate_credit_ledger")
    op.drop_table("candidate_credit_ledger")
    op.drop_index("uq_commerce_payments_paid_job", table_name="commerce_payments")
    op.drop_index("ix_commerce_payments_purpose_status", table_name="commerce_payments")
    op.drop_index("ix_commerce_payments_status", table_name="commerce_payments")
    op.drop_index("ix_commerce_payments_purpose", table_name="commerce_payments")
    op.drop_index("ix_commerce_payments_job_id", table_name="commerce_payments")
    op.drop_index("ix_commerce_payments_user_id", table_name="commerce_payments")
    op.drop_table("commerce_payments")
