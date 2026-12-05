import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import get_current_user, require_approved_recruiter, require_candidate, require_admin
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.commerce_payment import CandidateCreditLedger, CommercePayment, RazorpayWebhookEvent
from app.models.company import RecruiterProfile
from app.models.job import Job
from app.models.user import User
from app.schemas.payment import (
    AdminCommercePaymentResponse,
    CandidateCreditSummary,
    CommercePaymentResponse,
    RazorpayOrderResponse,
    RazorpayPaymentVerification,
)
from app.services.razorpay_service import RazorpayService


router = APIRouter(prefix="/payments", tags=["Payments"])
logger = logging.getLogger(__name__)
PRICE_PAISE = 1000
CREDIT_PACK_SIZE = 3
CANDIDATE_PURPOSE = "CANDIDATE_CREDITS"
RECRUITER_PURPOSE = "JOB_POSTING"


def _require_gateway() -> None:
    if not RazorpayService.configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Online payments are not configured.",
        )


def _order_response(payment: CommercePayment) -> RazorpayOrderResponse:
    return RazorpayOrderResponse(
        key_id=settings.RAZORPAY_KEY_ID,
        order_id=payment.razorpay_order_id,
        amount=payment.amount_paise,
        currency=payment.currency,
        purpose=payment.purpose,
        credits=payment.credits,
    )


async def _create_gateway_order(
    *, user_id: int, purpose: str, job_id: Optional[int] = None
) -> dict[str, Any]:
    try:
        return await RazorpayService.create_order(
            amount_paise=PRICE_PAISE,
            receipt=f"vxc_{uuid.uuid4().hex[:24]}",
            purpose=purpose,
            user_id=user_id,
            job_id=job_id,
        )
    except RuntimeError as error:
        logger.warning("Razorpay order creation failed (%s).", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not create the payment order. Please try again.",
        ) from error


async def _candidate_credit_totals(db: AsyncSession, candidate_id: int) -> tuple[int, int, int]:
    result = await db.execute(
        select(
            func.coalesce(func.sum(CandidateCreditLedger.credits_delta), 0),
            func.coalesce(
                func.sum(case((CandidateCreditLedger.credits_delta > 0, CandidateCreditLedger.credits_delta), else_=0)),
                0,
            ),
            func.coalesce(
                func.sum(case((CandidateCreditLedger.credits_delta < 0, -CandidateCreditLedger.credits_delta), else_=0)),
                0,
            ),
        ).where(CandidateCreditLedger.candidate_id == candidate_id)
    )
    balance, purchased, used = result.one()
    return int(balance), int(purchased), int(used)


@router.get("/candidate/credits", response_model=CandidateCreditSummary)
async def get_candidate_credits(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> CandidateCreditSummary:
    candidate_id = await db.scalar(
        select(CandidateProfile.id).where(CandidateProfile.user_id == current_user.id)
    )
    if candidate_id is None:
        raise HTTPException(status_code=404, detail="Candidate profile not found.")
    balance, purchased, used = await _candidate_credit_totals(db, candidate_id)
    return CandidateCreditSummary(
        available_credits=max(0, balance), total_purchased=purchased, total_used=used
    )


@router.post("/candidate/orders", response_model=RazorpayOrderResponse)
async def create_candidate_credit_order(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> RazorpayOrderResponse:
    _require_gateway()
    candidate = (
        await db.execute(
            select(CandidateProfile)
            .where(CandidateProfile.user_id == current_user.id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found.")

    existing = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.user_id == current_user.id,
                CommercePayment.purpose == CANDIDATE_PURPOSE,
                CommercePayment.status.in_(["CREATED", "AUTHORIZED"]),
            )
            .order_by(CommercePayment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing:
        await db.commit()
        return _order_response(existing)

    order = await _create_gateway_order(user_id=current_user.id, purpose=CANDIDATE_PURPOSE)
    if order.get("amount") != PRICE_PAISE or order.get("currency") != "INR" or not order.get("id"):
        await db.rollback()
        logger.error("Razorpay returned an order with unexpected amount or currency.")
        raise HTTPException(status_code=502, detail="Payment order could not be validated.")

    transaction = CommercePayment(
        user_id=current_user.id,
        purpose=CANDIDATE_PURPOSE,
        razorpay_order_id=order["id"],
        amount_paise=PRICE_PAISE,
        currency="INR",
        status="CREATED",
        fulfillment_status="PENDING",
        credits=CREDIT_PACK_SIZE,
    )
    db.add(transaction)
    await db.commit()
    return _order_response(transaction)


async def _load_owned_transaction(
    *, order_id: str, user_id: int, purpose: str, db: AsyncSession
) -> CommercePayment:
    transaction = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.razorpay_order_id == order_id,
                CommercePayment.user_id == user_id,
                CommercePayment.purpose == purpose,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Payment order not found.")
    return transaction


async def _fulfill_captured_payment(
    transaction: CommercePayment,
    gateway_payment: dict[str, Any],
    db: AsyncSession,
) -> bool:
    payment_id = gateway_payment.get("id")
    payment_order_id = gateway_payment.get("order_id")
    captured = gateway_payment.get("captured") is True or gateway_payment.get("status") == "captured"
    values_match = (
        payment_id
        and payment_order_id == transaction.razorpay_order_id
        and gateway_payment.get("amount") == transaction.amount_paise
        and gateway_payment.get("currency") == transaction.currency
        and captured
    )
    if not values_match:
        transaction.status = "REVIEW"
        transaction.fulfillment_status = "BLOCKED"
        transaction.failure_description = "Gateway payment details did not match the stored order."
        return False

    if transaction.status == "CAPTURED" and transaction.fulfillment_status == "FULFILLED":
        if transaction.razorpay_payment_id != payment_id:
            logger.error("Additional captured payment detected for a fulfilled Razorpay order.")
        return True

    transaction.status = "CAPTURED"
    transaction.razorpay_payment_id = payment_id
    transaction.payment_method = gateway_payment.get("method")
    transaction.failure_code = None
    transaction.failure_description = None
    transaction.verified_at = datetime.now(timezone.utc)

    if transaction.purpose == CANDIDATE_PURPOSE:
        candidate = (
            await db.execute(
                select(CandidateProfile)
                .join(User, User.id == CandidateProfile.user_id)
                .where(User.id == transaction.user_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not candidate:
            transaction.fulfillment_status = "BLOCKED"
            transaction.failure_description = "Candidate profile is unavailable for credit fulfillment."
            return False

        existing_entry = await db.scalar(
            select(CandidateCreditLedger.id).where(
                CandidateCreditLedger.payment_id == transaction.id
            )
        )
        if not existing_entry:
            db.add(
                CandidateCreditLedger(
                    candidate_id=candidate.id,
                    payment_id=transaction.id,
                    entry_type="PURCHASE",
                    credits_delta=transaction.credits,
                )
            )
        transaction.fulfillment_status = "FULFILLED"
        return True

    if transaction.purpose == RECRUITER_PURPOSE:
        job = (
            await db.execute(
                select(Job).where(Job.id == transaction.job_id).with_for_update()
            )
        ).scalar_one_or_none()
        profile = (
            await db.execute(
                select(RecruiterProfile)
                .where(RecruiterProfile.user_id == transaction.user_id)
                .options(selectinload(RecruiterProfile.company))
                .with_for_update()
            )
        ).scalar_one_or_none()
        user = await db.get(User, transaction.user_id) if transaction.user_id else None

        eligibility_ok = bool(
            job
            and profile
            and profile.company
            and user
            and user.is_active
            and user.is_verified
            and profile.is_approved
            and profile.company.is_verified
            and profile.company_id == job.company_id
            and profile.id == job.created_by_recruiter_id
        )
        if not eligibility_ok:
            transaction.fulfillment_status = "BLOCKED"
            transaction.failure_description = "Recruiter or company eligibility changed before fulfillment."
            return False

        if transaction.fulfillment_status == "FULFILLED" and job.status == "PENDING_APPROVAL":
            return True
        if job.status != "DRAFT":
            transaction.fulfillment_status = "BLOCKED"
            transaction.failure_description = "The associated job is no longer an unpaid draft."
            return False

        other_captured_payment = await db.scalar(
            select(CommercePayment.id).where(
                CommercePayment.job_id == job.id,
                CommercePayment.purpose == RECRUITER_PURPOSE,
                CommercePayment.status == "CAPTURED",
                CommercePayment.id != transaction.id,
            )
        )
        if other_captured_payment:
            transaction.fulfillment_status = "BLOCKED"
            transaction.failure_description = "Another captured payment already exists for this job."
            return False

        job.status = "PENDING_APPROVAL"
        transaction.fulfillment_status = "FULFILLED"
        return True

    transaction.fulfillment_status = "BLOCKED"
    transaction.failure_description = "Unsupported payment purpose."
    return False


async def _verify_user_payment(
    payload: RazorpayPaymentVerification,
    *,
    user_id: int,
    purpose: str,
    db: AsyncSession,
) -> CommercePaymentResponse:
    _require_gateway()
    if not RazorpayService.verify_checkout_signature(
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature,
    ):
        raise HTTPException(status_code=400, detail="Payment signature verification failed.")

    transaction = await _load_owned_transaction(
        order_id=payload.razorpay_order_id,
        user_id=user_id,
        purpose=purpose,
        db=db,
    )
    if transaction.status == "CAPTURED" and transaction.fulfillment_status == "FULFILLED":
        await db.commit()
        return CommercePaymentResponse.model_validate(transaction)

    try:
        payment = await RazorpayService.fetch_payment(payload.razorpay_payment_id)
    except RuntimeError as error:
        await db.rollback()
        raise HTTPException(
            status_code=502,
            detail="Payment status could not be confirmed with Razorpay. Please retry shortly.",
        ) from error

    gateway_status = payment.get("status")
    if gateway_status == "failed":
        transaction.status = "FAILED"
        transaction.failure_code = payment.get("error_code")
        transaction.failure_description = (payment.get("error_description") or "")[:500] or None
        await db.commit()
        raise HTTPException(status_code=402, detail="Razorpay did not capture this payment.")

    if gateway_status != "captured" and payment.get("captured") is not True:
        transaction.status = "AUTHORIZED" if gateway_status == "authorized" else "CREATED"
        await db.commit()
        raise HTTPException(status_code=409, detail="Payment has not been captured yet.")

    fulfilled = await _fulfill_captured_payment(transaction, payment, db)
    await db.commit()
    if not fulfilled:
        raise HTTPException(
            status_code=409,
            detail="Payment was received but fulfillment needs review. Contact support.",
        )
    return CommercePaymentResponse.model_validate(transaction)


@router.post("/candidate/verify", response_model=CommercePaymentResponse)
async def verify_candidate_payment(
    payload: RazorpayPaymentVerification,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> CommercePaymentResponse:
    return await _verify_user_payment(
        payload, user_id=current_user.id, purpose=CANDIDATE_PURPOSE, db=db
    )


@router.post("/recruiter/jobs/{job_id}/orders", response_model=RazorpayOrderResponse)
async def create_recruiter_job_order(
    job_id: int,
    current_user: User = Depends(require_approved_recruiter),
    db: AsyncSession = Depends(get_db),
) -> RazorpayOrderResponse:
    _require_gateway()
    if current_user.role != "RECRUITER":
        raise HTTPException(status_code=403, detail="This payment flow is for recruiters.")

    job = (
        await db.execute(select(Job).where(Job.id == job_id).with_for_update())
    ).scalar_one_or_none()
    profile = (
        await db.execute(
            select(RecruiterProfile)
            .where(RecruiterProfile.user_id == current_user.id)
            .options(selectinload(RecruiterProfile.company))
        )
    ).scalar_one_or_none()
    if not job or not profile or job.created_by_recruiter_id != profile.id:
        raise HTTPException(status_code=404, detail="Draft job not found.")
    if not profile.is_approved or not profile.company or not profile.company.is_verified:
        raise HTTPException(status_code=403, detail="Recruiter and company verification are required.")
    if job.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only unpaid draft jobs can be paid for.")

    paid = await db.scalar(
        select(CommercePayment.id).where(
            CommercePayment.job_id == job.id,
            CommercePayment.purpose == RECRUITER_PURPOSE,
            CommercePayment.status == "CAPTURED",
        )
    )
    if paid:
        raise HTTPException(status_code=409, detail="This job already has a captured posting payment.")

    existing = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.job_id == job.id,
                CommercePayment.user_id == current_user.id,
                CommercePayment.purpose == RECRUITER_PURPOSE,
                CommercePayment.status.in_(["CREATED", "AUTHORIZED"]),
            )
            .order_by(CommercePayment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing:
        await db.commit()
        return _order_response(existing)

    order = await _create_gateway_order(
        user_id=current_user.id, purpose=RECRUITER_PURPOSE, job_id=job.id
    )
    if order.get("amount") != PRICE_PAISE or order.get("currency") != "INR" or not order.get("id"):
        await db.rollback()
        logger.error("Razorpay returned an order with unexpected amount or currency.")
        raise HTTPException(status_code=502, detail="Payment order could not be validated.")

    transaction = CommercePayment(
        user_id=current_user.id,
        job_id=job.id,
        purpose=RECRUITER_PURPOSE,
        razorpay_order_id=order["id"],
        amount_paise=PRICE_PAISE,
        currency="INR",
        status="CREATED",
        fulfillment_status="PENDING",
    )
    db.add(transaction)
    await db.commit()
    return _order_response(transaction)


@router.post("/recruiter/verify", response_model=CommercePaymentResponse)
async def verify_recruiter_payment(
    payload: RazorpayPaymentVerification,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CommercePaymentResponse:
    if current_user.role != "RECRUITER":
        raise HTTPException(status_code=403, detail="This payment flow is for recruiters.")
    return await _verify_user_payment(
        payload, user_id=current_user.id, purpose=RECRUITER_PURPOSE, db=db
    )


@router.get("/candidate/history", response_model=list[CommercePaymentResponse])
async def get_candidate_payment_history(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> list[CommercePaymentResponse]:
    transactions = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.user_id == current_user.id,
                CommercePayment.purpose == CANDIDATE_PURPOSE,
            )
            .order_by(CommercePayment.created_at.desc())
        )
    ).scalars().all()
    return [CommercePaymentResponse.model_validate(row) for row in transactions]


@router.get("/recruiter/history", response_model=list[CommercePaymentResponse])
async def get_recruiter_payment_history(
    current_user: User = Depends(require_approved_recruiter),
    db: AsyncSession = Depends(get_db),
) -> list[CommercePaymentResponse]:
    if current_user.role != "RECRUITER":
        raise HTTPException(status_code=403, detail="This payment flow is for recruiters.")
    transactions = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.user_id == current_user.id,
                CommercePayment.purpose == RECRUITER_PURPOSE,
            )
            .order_by(CommercePayment.created_at.desc())
        )
    ).scalars().all()
    return [CommercePaymentResponse.model_validate(row) for row in transactions]


@router.get("/recruiter/jobs/{job_id}/status", response_model=Optional[CommercePaymentResponse])
async def get_recruiter_job_payment_status(
    job_id: int,
    current_user: User = Depends(require_approved_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Optional[CommercePaymentResponse]:
    if current_user.role != "RECRUITER":
        raise HTTPException(status_code=403, detail="This payment flow is for recruiters.")
    profile_id = await db.scalar(
        select(RecruiterProfile.id).where(RecruiterProfile.user_id == current_user.id)
    )
    job = await db.get(Job, job_id)
    if not job or job.created_by_recruiter_id != profile_id:
        raise HTTPException(status_code=404, detail="Job not found.")
    transaction = (
        await db.execute(
            select(CommercePayment)
            .where(
                CommercePayment.job_id == job_id,
                CommercePayment.user_id == current_user.id,
                CommercePayment.purpose == RECRUITER_PURPOSE,
            )
            .order_by(CommercePayment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return CommercePaymentResponse.model_validate(transaction) if transaction else None


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Payment webhook is not configured.")

    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    if not RazorpayService.verify_webhook_signature(body, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")

    try:
        event = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HTTPException(status_code=400, detail="Invalid webhook payload.") from error

    event_type = event.get("event", "")
    payload = event.get("payload") or {}
    payment_entity = ((payload.get("payment") or {}).get("entity") or {})
    order_entity = ((payload.get("order") or {}).get("entity") or {})
    order_id = payment_entity.get("order_id") or order_entity.get("id")
    payment_id = payment_entity.get("id")
    event_id = request.headers.get("X-Razorpay-Event-Id") or hashlib.sha256(body).hexdigest()

    if await db.scalar(
        select(RazorpayWebhookEvent.id).where(RazorpayWebhookEvent.event_id == event_id)
    ):
        return {"received": True, "duplicate": True}

    db.add(
        RazorpayWebhookEvent(
            event_id=event_id,
            event_type=event_type or "unknown",
            order_id=order_id,
            payment_id=payment_id,
        )
    )
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        return {"received": True, "duplicate": True}

    if event_type in {"payment.captured", "payment.authorized", "payment.failed"} and order_id:
        transaction = (
            await db.execute(
                select(CommercePayment)
                .where(CommercePayment.razorpay_order_id == order_id)
                .with_for_update()
            )
        ).scalar_one_or_none()

        if transaction:
            if event_type == "payment.failed":
                if transaction.status != "CAPTURED":
                    transaction.status = "FAILED"
                    transaction.failure_code = payment_entity.get("error_code")
                    transaction.failure_description = (
                        payment_entity.get("error_description") or ""
                    )[:500] or None
            elif event_type == "payment.authorized":
                if transaction.status not in {"CAPTURED", "REVIEW"}:
                    transaction.status = "AUTHORIZED"
            else:
                await _fulfill_captured_payment(transaction, payment_entity, db)

    elif event_type == "order.paid" and order_id:
        try:
            order_payments = await RazorpayService.fetch_order_payments(order_id)
        except RuntimeError as error:
            await db.rollback()
            raise HTTPException(status_code=502, detail="Could not reconcile paid order.") from error
        captured_payment = next(
            (
                item
                for item in order_payments.get("items", [])
                if item.get("status") == "captured" or item.get("captured") is True
            ),
            None,
        )
        if captured_payment:
            transaction = (
                await db.execute(
                    select(CommercePayment)
                    .where(CommercePayment.razorpay_order_id == order_id)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if transaction:
                await _fulfill_captured_payment(transaction, captured_payment, db)

    await db.commit()
    return {"received": True}


@router.get("/admin/summary")
async def get_admin_payment_summary(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(
                CommercePayment.purpose,
                CommercePayment.status,
                func.count(CommercePayment.id),
                func.coalesce(func.sum(CommercePayment.amount_paise), 0),
            ).group_by(CommercePayment.purpose, CommercePayment.status)
        )
    ).all()
    summary: dict[str, Any] = {
        "successful_count": 0,
        "successful_amount_paise": 0,
        "candidate_credit_purchases": 0,
        "candidate_credit_amount_paise": 0,
        "recruiter_job_payments": 0,
        "recruiter_job_amount_paise": 0,
        "pending_count": 0,
        "failed_count": 0,
        "review_count": 0,
    }
    for purpose, payment_status, count, amount in rows:
        if payment_status == "CAPTURED":
            summary["successful_count"] += count
            summary["successful_amount_paise"] += amount
            if purpose == CANDIDATE_PURPOSE:
                summary["candidate_credit_purchases"] += count
                summary["candidate_credit_amount_paise"] += amount
            elif purpose == RECRUITER_PURPOSE:
                summary["recruiter_job_payments"] += count
                summary["recruiter_job_amount_paise"] += amount
        elif payment_status in {"CREATED", "AUTHORIZED"}:
            summary["pending_count"] += count
        elif payment_status == "FAILED":
            summary["failed_count"] += count
        elif payment_status == "REVIEW":
            summary["review_count"] += count
    return summary


@router.get("/admin/transactions", response_model=list[AdminCommercePaymentResponse])
async def get_admin_payment_transactions(
    purpose: Optional[str] = None,
    payment_status: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[AdminCommercePaymentResponse]:
    stmt = (
        select(CommercePayment, User.full_name, User.email, Job.title)
        .outerjoin(User, User.id == CommercePayment.user_id)
        .outerjoin(Job, Job.id == CommercePayment.job_id)
        .order_by(CommercePayment.created_at.desc())
    )
    if purpose:
        stmt = stmt.where(CommercePayment.purpose == purpose.upper())
    if payment_status:
        stmt = stmt.where(CommercePayment.status == payment_status.upper())
    rows = (await db.execute(stmt.limit(500))).all()
    return [
        AdminCommercePaymentResponse(
            **CommercePaymentResponse.model_validate(transaction).model_dump(),
            user_name=user_name,
            user_email=user_email,
            job_title=job_title,
        )
        for transaction, user_name, user_email, job_title in rows
    ]
