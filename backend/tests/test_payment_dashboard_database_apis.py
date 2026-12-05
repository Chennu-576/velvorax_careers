from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.candidate import CandidateProfile
from app.models.company import Company, RecruiterProfile
from app.models.user import User


@pytest_asyncio.fixture
async def payment_dashboard_client() -> AsyncIterator[tuple[AsyncClient, dict[str, str]]]:
    # These checks use an isolated in-memory database and never connect to Supabase.
    test_engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    test_sessions = async_sessionmaker(test_engine, expire_on_commit=False)

    async def override_get_db() -> AsyncIterator:
        async with test_sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with test_sessions() as session:
        admin = User(
            email="dashboard-admin@example.test",
            hashed_password="unused-test-hash",
            full_name="Test Admin",
            role="SUPER_ADMIN",
            is_active=True,
            is_verified=True,
        )
        candidate = User(
            email="dashboard-candidate@example.test",
            hashed_password="unused-test-hash",
            full_name="Test Candidate",
            role="CANDIDATE",
            is_active=True,
            is_verified=True,
        )
        recruiter = User(
            email="dashboard-recruiter@example.test",
            hashed_password="unused-test-hash",
            full_name="Test Recruiter",
            role="RECRUITER",
            is_active=True,
            is_verified=True,
        )
        session.add_all([admin, candidate, recruiter])
        await session.flush()

        session.add(CandidateProfile(user_id=candidate.id))
        company = Company(
            name="Test Company",
            slug="test-company-payment-dashboard",
            is_verified=True,
            is_hiring_partner=True,
        )
        session.add(company)
        await session.flush()
        session.add(
            RecruiterProfile(
                user_id=recruiter.id,
                company_id=company.id,
                is_approved=True,
                verification_status="APPROVED",
            )
        )
        await session.commit()

        tokens = {
            "admin": create_access_token(admin.email, admin.role, admin.id),
            "candidate": create_access_token(candidate.email, candidate.role, candidate.id),
            "recruiter": create_access_token(recruiter.email, recruiter.role, recruiter.id),
        }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, tokens

    app.dependency_overrides.pop(get_db, None)
    await test_engine.dispose()


@pytest.mark.asyncio
async def test_admin_candidate_and_recruiter_payment_apis_read_database(
    payment_dashboard_client: tuple[AsyncClient, dict[str, str]],
):
    client, tokens = payment_dashboard_client

    candidate_headers = {"Authorization": f"Bearer {tokens['candidate']}"}
    candidate_history = await client.get(
        "/api/v1/payments/candidate/history", headers=candidate_headers
    )
    candidate_credits = await client.get(
        "/api/v1/payments/candidate/credits", headers=candidate_headers
    )
    assert candidate_history.status_code == 200
    assert candidate_history.json() == []
    assert candidate_credits.status_code == 200
    assert candidate_credits.json() == {
        "available_credits": 0,
        "total_purchased": 0,
        "total_used": 0,
    }

    recruiter_headers = {"Authorization": f"Bearer {tokens['recruiter']}"}
    recruiter_history = await client.get(
        "/api/v1/payments/recruiter/history", headers=recruiter_headers
    )
    assert recruiter_history.status_code == 200
    assert recruiter_history.json() == []

    admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}
    admin_stats = await client.get(
        "/api/v1/admin/dashboard/stats", headers=admin_headers
    )
    admin_transactions = await client.get(
        "/api/v1/payments/admin/transactions", headers=admin_headers
    )
    admin_payment_summary = await client.get(
        "/api/v1/payments/admin/summary", headers=admin_headers
    )
    assert admin_stats.status_code == 200
    assert admin_stats.json()["successful_payment_count"] == 0
    assert admin_stats.json()["total_successful_payment_amount"] == 0
    assert admin_transactions.status_code == 200
    assert admin_transactions.json() == []
    assert admin_payment_summary.status_code == 200
    assert admin_payment_summary.json()["successful_count"] == 0
