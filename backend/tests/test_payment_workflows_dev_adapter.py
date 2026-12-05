"""End-to-end payment workflow tests using an isolated development-only provider adapter.

The adapter replaces only Razorpay's HTTP transport. Checkout and webhook HMAC
validation still run through the production RazorpayService implementation.
No test data is written to the configured Supabase database.
"""

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.permissions import get_current_user, require_approved_recruiter, require_candidate
from app.core.security import create_access_token
from app.main import app
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.commerce_payment import CandidateCreditLedger, CommercePayment, RazorpayWebhookEvent
from app.models.company import Company, RecruiterProfile
from app.models.job import Job
from app.models.taxonomy import JobCategory
from app.models.user import User
from app.services.email_service import EmailService
from app.services.razorpay_service import RazorpayService


class DevelopmentPaymentAdapter:
    """Local deterministic order/payment transport; never included in runtime routes."""

    def __init__(self) -> None:
        self.orders: dict[str, dict[str, Any]] = {}
        self.payments: dict[str, dict[str, Any]] = {}
        self.order_sequence = 0
        self.payment_sequence = 0

    async def request(
        self, method: str, path: str, *, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if method == "POST" and path == "/orders":
            assert payload is not None
            self.order_sequence += 1
            order_id = f"order_dev_adapter_{self.order_sequence}"
            order = {
                "id": order_id,
                "amount": payload["amount"],
                "currency": payload["currency"],
                "receipt": payload["receipt"],
                "notes": payload["notes"],
            }
            self.orders[order_id] = order
            return order

        if method == "GET" and path.startswith("/payments/"):
            payment_id = path.rsplit("/", 1)[-1]
            if payment_id not in self.payments:
                raise RuntimeError("Test payment not found")
            return self.payments[payment_id]

        if method == "GET" and path.startswith("/orders/") and path.endswith("/payments"):
            order_id = path.split("/")[2]
            return {"items": [p for p in self.payments.values() if p["order_id"] == order_id]}

        raise AssertionError(f"Unexpected provider request: {method} {path}")

    def add_payment(self, order_id: str, status: str) -> dict[str, Any]:
        order = self.orders[order_id]
        self.payment_sequence += 1
        payment = {
            "id": f"pay_dev_adapter_{self.payment_sequence}",
            "order_id": order_id,
            "amount": order["amount"],
            "currency": order["currency"],
            "status": status,
            "captured": status == "captured",
            "method": "test_adapter",
        }
        self.payments[payment["id"]] = payment
        return payment


@dataclass
class PaymentTestContext:
    client: AsyncClient
    sessions: async_sessionmaker
    adapter: DevelopmentPaymentAdapter
    candidate: User
    recruiter: User
    candidate_token: str
    recruiter_token: str
    job_ids: list[int]
    published_job_id: int


def _checkout_signature(order_id: str, payment_id: str) -> str:
    """Create a test-secret HMAC; the production verifier validates this normally."""
    message = f"{order_id}|{payment_id}".encode()
    return hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), message, hashlib.sha256).hexdigest()


def _webhook_signature(body: bytes) -> str:
    return hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()


@pytest_asyncio.fixture
async def payment_test_context(monkeypatch: pytest.MonkeyPatch):
    if settings.ENVIRONMENT.lower() != "development":
        pytest.skip("Development payment adapter is disabled outside ENVIRONMENT=development")

    # Synthetic test-only secrets; none are read from or written to the real .env.
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_dev_adapter")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "development-adapter-checkout-secret")
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "development-adapter-webhook-secret")

    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with sessions() as session:
            yield session

    candidate = User(
        email="payment-candidate@example.test",
        hashed_password="unused-test-hash",
        full_name="Test Candidate",
        role="CANDIDATE",
        is_active=True,
        is_verified=True,
    )
    recruiter = User(
        email="payment-recruiter@example.test",
        hashed_password="unused-test-hash",
        full_name="Test Recruiter",
        role="RECRUITER",
        is_active=True,
        is_verified=True,
    )
    async with sessions() as session:
        session.add_all([candidate, recruiter])
        await session.flush()
        session.add(CandidateProfile(user_id=candidate.id))
        company = Company(
            name="Payment Adapter Test Company",
            slug="payment-adapter-test-company",
            is_verified=True,
            is_hiring_partner=True,
            verification_status="APPROVED",
        )
        session.add(company)
        category = JobCategory(
            name="Payment Adapter Test Category",
            slug="payment-adapter-test-category",
            category_type="IT",
        )
        session.add(category)
        await session.flush()
        recruiter_profile = RecruiterProfile(
            user_id=recruiter.id,
            company_id=company.id,
            is_approved=True,
            verification_status="APPROVED",
        )
        session.add(recruiter_profile)
        await session.flush()
        jobs = [
            Job(
                title=f"Payment Adapter Draft {index}",
                slug=f"payment-adapter-draft-{index}",
                company_id=company.id,
                category_id=category.id,
                created_by_recruiter_id=recruiter_profile.id,
                description="Isolated test-only job draft.",
                status="DRAFT",
            )
            for index in range(1, 5)
        ]
        published_job = Job(
            title="Payment Adapter Published Job",
            slug="payment-adapter-published-job",
            company_id=company.id,
            category_id=category.id,
            created_by_recruiter_id=recruiter_profile.id,
            description="Isolated published job for credit ledger testing.",
            status="PUBLISHED",
        )
        session.add_all(jobs)
        session.add(published_job)
        await session.commit()
        job_ids = [job.id for job in jobs]
        published_job_id = published_job.id

    adapter = DevelopmentPaymentAdapter()
    monkeypatch.setattr(RazorpayService, "_request", staticmethod(adapter.request))

    async def override_candidate():
        return candidate

    async def override_recruiter():
        return recruiter

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_candidate] = override_candidate
    app.dependency_overrides[require_approved_recruiter] = override_recruiter
    app.dependency_overrides[get_current_user] = override_recruiter

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield PaymentTestContext(
                client=client,
                sessions=sessions,
                adapter=adapter,
                candidate=candidate,
                recruiter=recruiter,
                candidate_token=create_access_token(candidate.email, candidate.role, candidate.id),
                recruiter_token=create_access_token(recruiter.email, recruiter.role, recruiter.id),
                job_ids=job_ids,
                published_job_id=published_job_id,
            )
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(require_candidate, None)
        app.dependency_overrides.pop(require_approved_recruiter, None)
        app.dependency_overrides.pop(get_current_user, None)
        await engine.dispose()


async def _create_candidate_order(ctx: PaymentTestContext) -> dict[str, Any]:
    response = await ctx.client.post(
        "/api/v1/payments/candidate/orders",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
    )
    assert response.status_code == 200, response.text
    order = response.json()
    assert order["amount"] == 1000
    assert order["currency"] == "INR"
    assert order["purpose"] == "CANDIDATE_CREDITS"
    assert order["credits"] == 3
    return order


async def _create_recruiter_order(ctx: PaymentTestContext, job_id: int) -> dict[str, Any]:
    response = await ctx.client.post(
        f"/api/v1/payments/recruiter/jobs/{job_id}/orders",
        headers={"Authorization": f"Bearer {ctx.recruiter_token}"},
    )
    assert response.status_code == 200, response.text
    order = response.json()
    assert order["amount"] == 1000
    assert order["currency"] == "INR"
    assert order["purpose"] == "JOB_POSTING"
    return order


async def _verify_checkout(
    ctx: PaymentTestContext, order: dict[str, Any], payment: dict[str, Any], role: str
):
    token = ctx.candidate_token if role == "candidate" else ctx.recruiter_token
    response = await ctx.client.post(
        f"/api/v1/payments/{role}/verify",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "razorpay_order_id": order["order_id"],
            "razorpay_payment_id": payment["id"],
            "razorpay_signature": _checkout_signature(order["order_id"], payment["id"]),
        },
    )
    return response


async def _send_webhook(
    ctx: PaymentTestContext, event: dict[str, Any], event_id: str, *, valid_signature: bool = True
):
    body = json.dumps(event, separators=(",", ":")).encode()
    signature = _webhook_signature(body) if valid_signature else "invalid-signature"
    return await ctx.client.post(
        "/api/v1/payments/webhook",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": signature,
            "X-Razorpay-Event-Id": event_id,
        },
    )


@pytest.mark.asyncio
async def test_candidate_order_success_uses_real_hmac_verifier_and_is_idempotent(
    payment_test_context, monkeypatch: pytest.MonkeyPatch
):
    ctx = payment_test_context
    order = await _create_candidate_order(ctx)
    payment = ctx.adapter.add_payment(order["order_id"], "captured")

    bad_signature = await ctx.client.post(
        "/api/v1/payments/candidate/verify",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
        json={
            "razorpay_order_id": order["order_id"],
            "razorpay_payment_id": payment["id"],
            "razorpay_signature": "not-a-valid-hmac",
        },
    )
    assert bad_signature.status_code == 400

    verified = await _verify_checkout(ctx, order, payment, "candidate")
    repeated = await _verify_checkout(ctx, order, payment, "candidate")
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "CAPTURED"
    assert verified.json()["fulfillment_status"] == "FULFILLED"
    assert repeated.status_code == 200, repeated.text

    credits = await ctx.client.get(
        "/api/v1/payments/candidate/credits",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
    )
    assert credits.status_code == 200
    assert credits.json() == {"available_credits": 3, "total_purchased": 3, "total_used": 0}

    async def suppress_test_email(**_kwargs):
        return True

    monkeypatch.setattr(
        EmailService,
        "send_application_confirmation_email",
        staticmethod(suppress_test_email),
    )
    apply = await ctx.client.post(
        "/api/v1/applications",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
        json={"job_id": ctx.published_job_id},
    )
    duplicate_application = await ctx.client.post(
        "/api/v1/applications",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
        json={"job_id": ctx.published_job_id},
    )
    assert apply.status_code == 201, apply.text
    assert duplicate_application.status_code == 409
    credits_after_application = await ctx.client.get(
        "/api/v1/payments/candidate/credits",
        headers={"Authorization": f"Bearer {ctx.candidate_token}"},
    )
    assert credits_after_application.json() == {
        "available_credits": 2,
        "total_purchased": 3,
        "total_used": 1,
    }

    async with ctx.sessions() as session:
        entries = (await session.execute(select(CandidateCreditLedger).order_by(CandidateCreditLedger.id))).scalars().all()
        assert [entry.credits_delta for entry in entries] == [3, -1]
        assert entries[0].payment_id is not None
        assert entries[1].application_id is not None


@pytest.mark.asyncio
async def test_candidate_failure_and_cancel_do_not_grant_credits(payment_test_context):
    ctx = payment_test_context
    failed_order = await _create_candidate_order(ctx)
    failed_payment = ctx.adapter.add_payment(failed_order["order_id"], "failed")
    failed = await _verify_checkout(ctx, failed_order, failed_payment, "candidate")
    assert failed.status_code == 402

    cancelled_order = await _create_candidate_order(ctx)
    retry_order = await _create_candidate_order(ctx)
    assert retry_order["order_id"] == cancelled_order["order_id"]

    async with ctx.sessions() as session:
        payment_rows = (await session.execute(select(CommercePayment).order_by(CommercePayment.id))).scalars().all()
        ledger_count = await session.scalar(select(func.count(CandidateCreditLedger.id)))
        assert [row.status for row in payment_rows] == ["FAILED", "CREATED"]
        assert ledger_count == 0
        assert payment_rows[1].razorpay_order_id == cancelled_order["order_id"]


@pytest.mark.asyncio
async def test_recruiter_order_success_fulfills_only_to_pending_approval(payment_test_context):
    ctx = payment_test_context
    job_id = ctx.job_ids[0]
    order = await _create_recruiter_order(ctx, job_id)
    payment = ctx.adapter.add_payment(order["order_id"], "captured")

    verified = await _verify_checkout(ctx, order, payment, "recruiter")
    repeated = await _verify_checkout(ctx, order, payment, "recruiter")
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "CAPTURED"
    assert repeated.status_code == 200

    async with ctx.sessions() as session:
        job = await session.get(Job, job_id)
        transactions = (await session.execute(select(CommercePayment))).scalars().all()
        assert job.status == "PENDING_APPROVAL"
        assert job.status != "PUBLISHED"
        assert len(transactions) == 1
        assert transactions[0].fulfillment_status == "FULFILLED"
        assert await session.scalar(select(func.count(CandidateCreditLedger.id))) == 0


@pytest.mark.asyncio
async def test_recruiter_failure_and_checkout_cancel_keep_draft_retryable(payment_test_context):
    ctx = payment_test_context
    job_id = ctx.job_ids[1]
    failed_order = await _create_recruiter_order(ctx, job_id)
    failed_payment = ctx.adapter.add_payment(failed_order["order_id"], "failed")
    failed = await _verify_checkout(ctx, failed_order, failed_payment, "recruiter")
    assert failed.status_code == 402

    cancelled_order = await _create_recruiter_order(ctx, job_id)
    retry_order = await _create_recruiter_order(ctx, job_id)
    assert retry_order["order_id"] == cancelled_order["order_id"]

    async with ctx.sessions() as session:
        job = await session.get(Job, job_id)
        payments = (await session.execute(select(CommercePayment).order_by(CommercePayment.id))).scalars().all()
        assert job.status == "DRAFT"
        assert [payment.status for payment in payments] == ["FAILED", "CREATED"]
        assert all(payment.fulfillment_status == "PENDING" for payment in payments)


@pytest.mark.asyncio
async def test_captured_webhook_signature_and_duplicate_delivery_are_idempotent(payment_test_context):
    ctx = payment_test_context
    order = await _create_candidate_order(ctx)
    payment = ctx.adapter.add_payment(order["order_id"], "captured")
    event = {
        "event": "payment.captured",
        "payload": {"payment": {"entity": payment}},
    }

    rejected = await _send_webhook(ctx, event, "evt-invalid-signature", valid_signature=False)
    assert rejected.status_code == 400
    accepted = await _send_webhook(ctx, event, "evt-captured-once")
    duplicate = await _send_webhook(ctx, event, "evt-captured-once")
    assert accepted.status_code == 200
    assert duplicate.status_code == 200
    assert duplicate.json()["duplicate"] is True

    async with ctx.sessions() as session:
        transaction = (await session.execute(select(CommercePayment))).scalar_one()
        assert transaction.status == "CAPTURED"
        assert transaction.fulfillment_status == "FULFILLED"
        assert await session.scalar(select(func.count(CandidateCreditLedger.id))) == 1
        assert await session.scalar(select(func.count(RazorpayWebhookEvent.id))) == 1


@pytest.mark.asyncio
async def test_authorized_failed_and_order_paid_webhooks_update_state(payment_test_context):
    ctx = payment_test_context
    authorized_order = await _create_candidate_order(ctx)
    authorized_payment = ctx.adapter.add_payment(authorized_order["order_id"], "authorized")
    authorized_event = {
        "event": "payment.authorized",
        "payload": {"payment": {"entity": authorized_payment}},
    }
    authorized_response = await _send_webhook(ctx, authorized_event, "evt-authorized")
    assert authorized_response.status_code == 200

    failed_event = {
        "event": "payment.failed",
        "payload": {"payment": {"entity": {**authorized_payment, "status": "failed", "captured": False}}},
    }
    failed_response = await _send_webhook(ctx, failed_event, "evt-failed")
    assert failed_response.status_code == 200

    paid_order = await _create_candidate_order(ctx)
    captured_payment = ctx.adapter.add_payment(paid_order["order_id"], "captured")
    order_paid_event = {
        "event": "order.paid",
        "payload": {"order": {"entity": {"id": paid_order["order_id"]}}},
    }
    paid_response = await _send_webhook(ctx, order_paid_event, "evt-order-paid")
    assert paid_response.status_code == 200

    async with ctx.sessions() as session:
        rows = (await session.execute(select(CommercePayment).order_by(CommercePayment.id))).scalars().all()
        assert [row.status for row in rows] == ["FAILED", "CAPTURED"]
        assert all(row.fulfillment_status == expected for row, expected in zip(rows, ["PENDING", "FULFILLED"]))
        assert captured_payment["id"] == rows[1].razorpay_payment_id
        ledger = (await session.execute(select(CandidateCreditLedger))).scalars().all()
        assert len(ledger) == 1
        assert ledger[0].payment_id == rows[1].id
        assert await session.scalar(select(func.count(RazorpayWebhookEvent.id))) == 3
