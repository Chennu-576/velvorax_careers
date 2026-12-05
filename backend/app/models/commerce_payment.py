from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CommercePayment(Base):
    """Auditable Razorpay checkout transaction, separate from invoice payments."""

    __tablename__ = "commerce_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    purpose: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    razorpay_order_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    razorpay_payment_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True, nullable=True)
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="CREATED", nullable=False, index=True)
    fulfillment_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    credits: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    payment_method: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    failure_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    failure_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User")
    job = relationship("Job")
    credit_entry = relationship("CandidateCreditLedger", back_populates="payment", uselist=False)

    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="ck_commerce_payments_amount_positive"),
        CheckConstraint("credits >= 0", name="ck_commerce_payments_credits_nonnegative"),
        Index("ix_commerce_payments_purpose_status", "purpose", "status"),
        Index(
            "uq_commerce_payments_paid_job",
            "job_id",
            unique=True,
            postgresql_where=(status == "CAPTURED") & (purpose == "JOB_POSTING"),
            sqlite_where=(status == "CAPTURED") & (purpose == "JOB_POSTING"),
        ),
    )


class CandidateCreditLedger(Base):
    """Append-only source of truth for purchased and consumed application credits."""

    __tablename__ = "candidate_credit_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("candidate_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    payment_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("commerce_payments.id", ondelete="RESTRICT"), nullable=True
    )
    application_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("applications.id", ondelete="RESTRICT"), nullable=True
    )
    entry_type: Mapped[str] = mapped_column(String(20), nullable=False)
    credits_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    payment = relationship("CommercePayment", back_populates="credit_entry")

    __table_args__ = (
        CheckConstraint("credits_delta <> 0", name="ck_candidate_credit_ledger_nonzero"),
        UniqueConstraint("payment_id", name="uq_candidate_credit_ledger_payment"),
        UniqueConstraint("application_id", name="uq_candidate_credit_ledger_application"),
        Index("ix_candidate_credit_ledger_candidate_created", "candidate_id", "created_at"),
    )


class RazorpayWebhookEvent(Base):
    """Idempotency record for Razorpay webhook delivery."""

    __tablename__ = "razorpay_webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    order_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    payment_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
