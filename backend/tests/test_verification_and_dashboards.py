import uuid
from datetime import datetime, timedelta, timezone
import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.database import async_session_maker, engine, Base
from app.core.security import get_password_hash
from app.core.config import settings
from app.models.user import User
from app.models.company import Company, RecruiterProfile
from app.models.finance import Invoice
from app.models.taxonomy import JobCategory
from app.models.job import Job
from app.models.candidate import CandidateProfile
from app.models.application import Application, Interview
from app.services.email_service import EmailService


@pytest_asyncio.fixture(autouse=True)
async def _setup_schema(monkeypatch):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def _noop_email(*args, **kwargs):
        return True

    monkeypatch.setattr(EmailService, "send_verification_email", staticmethod(_noop_email))
    monkeypatch.setattr(EmailService, "send_job_status_notification", staticmethod(_noop_email))
    yield


@pytest.mark.asyncio
async def test_recruiter_verification_workflow_and_company_non_reset(async_client, test_admin):
    email = f"rec.flow.{uuid.uuid4().hex[:6]}@velvorax.tech"
    pwd = "TestAuth@Sec2026!"

    # 1. Register recruiter without GSTIN/CIN
    reg_res = await async_client.post(
        "/api/v1/auth/register/recruiter",
        json={
            "full_name": "Verification Tester",
            "work_email": email,
            "phone": "+91 9999999999",
            "company_name": f"VerifyCo {uuid.uuid4().hex[:5]}",
            "company_website": "https://verifyco.example.com",
            "company_location": "Hyderabad, India",
            "designation": "HR Lead",
            "password": pwd,
            "confirm_password": pwd,
            "terms_accepted": True,
        },
    )
    assert reg_res.status_code == 201, reg_res.text

    # 2. Unverified email cannot log in
    login_unverified = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": pwd, "role": "Recruiter/HR"},
    )
    assert login_unverified.status_code == 403

    # Mark email verified in DB
    async with async_session_maker() as db:
        u = (await db.execute(select(User).where(User.email == email))).scalar_one()
        u.is_verified = True
        cat = (await db.execute(select(JobCategory))).scalars().first()
        if not cat:
            cat = JobCategory(name="Software Dev", slug=f"sw-{uuid.uuid4().hex[:4]}", category_type="IT")
            db.add(cat)
        await db.commit()
        cat_id = cat.id

    login_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": pwd, "role": "Recruiter/HR"},
    )
    assert login_res.status_code == 200
    rec_headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    # 3. Dashboard shows Not Submitted & job_posting_eligible = False
    dash = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash["email_verified"] is True
    assert dash["recruiter_approved"] is False
    assert dash["company_verified"] is False
    assert dash["job_posting_eligible"] is False
    assert dash["verification_status"] == "Not Submitted"

    # 4. Ineligible recruiter cannot post job or view protected ATS applications
    job_fail = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={"title": "Blocked Job", "category_id": cat_id, "description": "Should fail"},
    )
    assert job_fail.status_code == 403
    apps_fail = await async_client.get("/api/v1/recruiter/applications", headers=rec_headers)
    assert apps_fail.status_code == 403

    # 5. Submit for Admin Verification & prevent duplicate submission
    sub1 = await async_client.post("/api/v1/recruiters/verification/submit", headers=rec_headers)
    assert sub1.status_code == 200
    assert sub1.json()["recruiter_verification_status"] == "PENDING"
    assert sub1.json()["company_verification_status"] == "PENDING"

    comp = (await async_client.get("/api/v1/recruiters/company", headers=rec_headers)).json()
    rec_profile = (await async_client.get("/api/v1/recruiters/profile", headers=rec_headers)).json()
    admin_recruiters = (await async_client.get("/api/v1/admin/recruiters", headers=test_admin["headers"])).json()
    admin_companies = (await async_client.get("/api/v1/admin/companies", headers=test_admin["headers"])).json()
    assert next(r for r in admin_recruiters if r["id"] == rec_profile["id"])["verification_status"] == "PENDING"
    assert next(c for c in admin_companies if c["id"] == comp["id"])["verification_status"] == "PENDING"

    sub2 = await async_client.post("/api/v1/recruiters/verification/submit", headers=rec_headers)
    assert sub2.status_code == 409

    # 6. Admin requests additional info on company, recruiter updates and resubmits
    info_res = await async_client.patch(
        f"/api/v1/admin/companies/{comp['id']}/verify",
        headers=test_admin["headers"],
        json={"action": "REQUEST_INFO", "reason": "Please add company description."},
    )
    assert info_res.status_code == 200
    assert info_res.json()["verification_status"] == "INFO_REQUIRED"
    recruiter_info_res = await async_client.patch(
        f"/api/v1/admin/recruiters/{rec_profile['id']}/approval",
        headers=test_admin["headers"],
        json={"action": "REQUEST_INFO", "reason": "Please complete recruiter details."},
    )
    assert recruiter_info_res.status_code == 200
    dash_info = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_info["recruiter_verification_status"] == "INFO_REQUIRED"
    assert dash_info["company_verification_status"] == "INFO_REQUIRED"

    recruiter_reject = await async_client.patch(
        f"/api/v1/admin/recruiters/{rec_profile['id']}/approval",
        headers=test_admin["headers"],
        json={"action": "REJECT", "reason": "Recruiter details need correction."},
    )
    assert recruiter_reject.status_code == 200
    dash_rejected = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_rejected["recruiter_verification_status"] == "REJECTED"
    assert dash_rejected["company_verification_status"] == "INFO_REQUIRED"

    company_reject = await async_client.patch(
        f"/api/v1/admin/companies/{comp['id']}/verify",
        headers=test_admin["headers"],
        json={"action": "REJECT", "reason": "Company evidence needs correction."},
    )
    assert company_reject.status_code == 200
    dash_both_rejected = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_both_rejected["recruiter_verification_status"] == "REJECTED"
    assert dash_both_rejected["company_verification_status"] == "REJECTED"
    admin_recruiters = (await async_client.get("/api/v1/admin/recruiters", headers=test_admin["headers"])).json()
    admin_companies = (await async_client.get("/api/v1/admin/companies", headers=test_admin["headers"])).json()
    assert next(r for r in admin_recruiters if r["id"] == rec_profile["id"])["verification_status"] == "REJECTED"
    assert next(c for c in admin_companies if c["id"] == comp["id"])["verification_status"] == "REJECTED"

    upd_comp = await async_client.put(
        "/api/v1/recruiters/company",
        headers=rec_headers,
        json={"description": "Enterprise software engineering partner."},
    )
    assert upd_comp.status_code == 200

    resub = await async_client.post("/api/v1/recruiters/verification/submit", headers=rec_headers)
    assert resub.status_code == 200
    assert resub.json()["recruiter_verification_status"] == "PENDING"
    assert resub.json()["company_verification_status"] == "PENDING"

    # 7. Company approval alone must not approve the recruiter profile.
    app_comp = await async_client.patch(
        f"/api/v1/admin/companies/{comp['id']}/verify",
        headers=test_admin["headers"],
        json={"action": "APPROVE", "notes": "Verified website and profile.", "is_hiring_partner": True},
    )
    assert app_comp.status_code == 200
    dash_company_only = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_company_only["recruiter_approved"] is False
    assert dash_company_only["company_verified"] is True
    assert dash_company_only["job_posting_eligible"] is False
    recruiter_only_blocked = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={"title": "Blocked Without Recruiter Approval", "category_id": cat_id, "description": "Should fail"},
    )
    assert recruiter_only_blocked.status_code == 403
    admin_recruiters = (await async_client.get("/api/v1/admin/recruiters", headers=test_admin["headers"])).json()
    assert next(r for r in admin_recruiters if r["id"] == rec_profile["id"])["verification_status"] == "PENDING"

    # 8. Recruiter approval is also independent: company is already verified.
    app_rec = await async_client.patch(
        f"/api/v1/admin/recruiters/{rec_profile['id']}/approval",
        headers=test_admin["headers"],
        json={"action": "APPROVE"},
    )
    assert app_rec.status_code == 200
    dash_mid = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_mid["recruiter_approved"] is True
    assert dash_mid["company_verified"] is True
    assert dash_mid["job_posting_eligible"] is True
    admin_recruiters = (await async_client.get("/api/v1/admin/recruiters", headers=test_admin["headers"])).json()
    assert next(r for r in admin_recruiters if r["id"] == rec_profile["id"])["verification_status"] == "APPROVED"
    admin_companies = (await async_client.get("/api/v1/admin/companies", headers=test_admin["headers"])).json()
    assert next(c for c in admin_companies if c["id"] == comp["id"])["verification_status"] == "APPROVED"

    # Rejection of one verification leaves the other approval untouched.
    comp_revoke = await async_client.patch(
        f"/api/v1/admin/companies/{comp['id']}/verify",
        headers=test_admin["headers"],
        json={"action": "REJECT", "reason": "Verification evidence needs correction."},
    )
    assert comp_revoke.status_code == 200
    dash_company_rejected = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_company_rejected["recruiter_approved"] is True
    assert dash_company_rejected["company_verified"] is False
    assert dash_company_rejected["job_posting_eligible"] is False
    company_only_blocked = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={"title": "Blocked Without Company Verification", "category_id": cat_id, "description": "Should fail"},
    )
    assert company_only_blocked.status_code == 403

    app_comp = await async_client.patch(
        f"/api/v1/admin/companies/{comp['id']}/verify",
        headers=test_admin["headers"],
        json={"action": "APPROVE", "notes": "Evidence re-reviewed.", "is_hiring_partner": True},
    )
    assert app_comp.status_code == 200

    dash_ok = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_ok["job_posting_eligible"] is True
    assert dash_ok["verification_status"] == "Verified / Successful"
    admin_companies = (await async_client.get("/api/v1/admin/companies", headers=test_admin["headers"])).json()
    assert next(c for c in admin_companies if c["id"] == comp["id"])["verification_status"] == "APPROVED"

    # 9. Repeated company profile updates must NOT reset approvals
    upd_again = await async_client.put(
        "/api/v1/recruiters/company",
        headers=rec_headers,
        json={"website": "https://verifyco.example.com/updated", "company_size": "50-200"},
    )
    assert upd_again.status_code == 200
    assert upd_again.json()["is_verified"] is True

    dash_still_ok = (await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)).json()
    assert dash_still_ok["company_verified"] is True
    assert dash_still_ok["recruiter_approved"] is True
    assert dash_still_ok["job_posting_eligible"] is True

    async with async_session_maker() as db:
        user_record = await db.get(User, u.id)
        user_record.is_verified = False
        await db.commit()
    unverified_email_job = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={"title": "Blocked Unverified Email Job", "category_id": cat_id, "description": "Should fail"},
    )
    assert unverified_email_job.status_code == 403
    async with async_session_maker() as db:
        user_record = await db.get(User, u.id)
        user_record.is_verified = True
        await db.commit()

    # 10. Eligible recruiter submits vacancy -> PENDING_APPROVAL -> Admin Pending Queue -> Approve -> Public
    job_res = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={
            "title": "Verified Full Stack Engineer",
            "category_id": cat_id,
            "description": "Build Next.js and FastAPI systems.",
            "skills": ["Python", "Next.js"],
        },
    )
    assert job_res.status_code == 201
    job_data = job_res.json()
    assert job_data["status"] == "PENDING_APPROVAL"

    pending_list = (await async_client.get("/api/v1/admin/jobs/pending", headers=test_admin["headers"])).json()
    assert any(j["id"] == job_data["id"] for j in pending_list)

    approve_job = await async_client.post(
        f"/api/v1/admin/jobs/{job_data['id']}/approve",
        headers=test_admin["headers"],
    )
    assert approve_job.status_code == 200

    # Public GET /jobs requires no auth and includes approved job
    public_jobs = await async_client.get("/api/v1/jobs")
    assert public_jobs.status_code == 200
    assert any(j["id"] == job_data["id"] for j in public_jobs.json()["items"])
    recruiter_dash_after_approve = (
        await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)
    ).json()
    assert recruiter_dash_after_approve["published_jobs"] >= 1

    rejected_job = await async_client.post(
        "/api/v1/jobs",
        headers=rec_headers,
        json={
            "title": "Rejected Test Vacancy",
            "category_id": cat_id,
            "description": "A test vacancy used to verify moderation status propagation.",
        },
    )
    assert rejected_job.status_code == 201
    reject_job = await async_client.post(
        f"/api/v1/admin/jobs/{rejected_job.json()['id']}/reject",
        headers=test_admin["headers"],
        json={"reason": "Test rejection reason."},
    )
    assert reject_job.status_code == 200
    assert reject_job.json()["status"] == "REJECTED"
    recruiter_dash_after_reject = (
        await async_client.get("/api/v1/recruiters/dashboard", headers=rec_headers)
    ).json()
    assert recruiter_dash_after_reject["rejected_jobs"] >= 1
    rejected_in_admin = await async_client.get(
        "/api/v1/admin/jobs",
        params={"status_filter": "REJECTED"},
        headers=test_admin["headers"],
    )
    assert rejected_in_admin.status_code == 200
    assert any(j["id"] == rejected_job.json()["id"] for j in rejected_in_admin.json())
    public_after_reject = await async_client.get("/api/v1/jobs")
    assert all(j["id"] != rejected_job.json()["id"] for j in public_after_reject.json()["items"])


@pytest.mark.asyncio
async def test_dashboard_counts_and_job_expiry(async_client, test_admin, test_recruiter, test_candidate):
    now = datetime.now(timezone.utc)
    async with async_session_maker() as db:
        cat = (await db.execute(select(JobCategory))).scalars().first()
        if not cat:
            cat = JobCategory(name="Cloud", slug=f"cloud-{uuid.uuid4().hex[:4]}", category_type="IT")
            db.add(cat)
            await db.flush()

        pub_job = Job(
            title="Active Cloud Role",
            slug=f"active-cloud-{uuid.uuid4().hex[:6]}",
            company_id=test_recruiter["company_id"],
            category_id=cat.id,
            description="Active",
            status="PUBLISHED",
            application_deadline=now + timedelta(days=30),
        )
        exp_job = Job(
            title="Expired Cloud Role",
            slug=f"expired-cloud-{uuid.uuid4().hex[:6]}",
            company_id=test_recruiter["company_id"],
            category_id=cat.id,
            description="Expired",
            status="PUBLISHED",
            application_deadline=now - timedelta(days=1),
        )
        rej_job = Job(
            title="Rejected Cloud Role",
            slug=f"rejected-cloud-{uuid.uuid4().hex[:6]}",
            company_id=test_recruiter["company_id"],
            category_id=cat.id,
            description="Rejected",
            status="REJECTED",
            rejection_reason="Incomplete details",
        )
        db.add_all([pub_job, exp_job, rej_job])
        await db.flush()

        cand_prof = (
            await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == test_candidate["user"].id))
        ).scalar_one()
        app1 = Application(job_id=pub_job.id, candidate_id=cand_prof.id, status="SHORTLISTED")
        db.add(app1)
        await db.flush()
        db.add(Interview(application_id=app1.id, scheduled_by_recruiter_id=test_recruiter["user"].id, scheduled_time=now + timedelta(days=2), status="SCHEDULED"))
        await db.commit()
        pub_id, exp_id, rej_id = pub_job.id, exp_job.id, rej_job.id

    # Public listing must include pub_job and exclude exp_job & rej_job
    pub_res = await async_client.get("/api/v1/jobs?page_size=100")
    assert pub_res.status_code == 200
    pub_ids = {j["id"] for j in pub_res.json()["items"]}
    assert pub_id in pub_ids
    assert exp_id not in pub_ids
    assert rej_id not in pub_ids

    # Recruiter dashboard counts
    rec_dash = (await async_client.get("/api/v1/recruiters/dashboard", headers=test_recruiter["headers"])).json()
    assert rec_dash["published_jobs"] == 1
    assert rec_dash["expired_jobs"] == 1
    assert rec_dash["rejected_jobs"] == 1
    assert rec_dash["total_applicants"] == 1
    assert rec_dash["shortlisted_candidates"] == 1
    assert rec_dash["interviews_scheduled"] == 1

    # Admin dashboard counts
    adm_dash = (await async_client.get("/api/v1/admin/dashboard/stats", headers=test_admin["headers"])).json()
    assert adm_dash["expired_jobs"] >= 1
    assert adm_dash["rejected_jobs"] >= 1
    assert adm_dash["verified_companies"] >= 1
    assert adm_dash["verified_recruiters"] >= 1


@pytest.mark.asyncio
async def test_invoice_list_serializes_nested_items_and_returns_cors_headers(async_client, test_admin):
    origin = settings.CORS_ORIGINS[0]
    created = await async_client.post(
        "/api/v1/admin/finance/invoices",
        headers=test_admin["headers"],
        json={
            "customer_name": "Invoice Serialization Test",
            "customer_email": "invoice-test@example.invalid",
            "currency": "INR",
            "items": [
                {
                    "description": "Portal serialization test item",
                    "quantity": 2,
                    "unit_price": 125.0,
                    "line_total": 250.0,
                }
            ],
        },
    )
    assert created.status_code == 201, created.text

    response = await async_client.get(
        "/api/v1/admin/finance/invoices",
        headers={**test_admin["headers"], "Origin": origin},
    )
    assert response.status_code == 200, response.text
    assert response.headers["access-control-allow-origin"] == origin
    invoice = next(item for item in response.json() if item["id"] == created.json()["id"])
    assert invoice["items"] == [
        {
            "description": "Portal serialization test item",
            "quantity": 2,
            "unit_price": 125.0,
            "line_total": 250.0,
        }
    ]


@pytest.mark.asyncio
async def test_admin_pending_jobs_includes_all_status_matches_with_complete_details(
    async_client, test_admin, test_recruiter
):
    now = datetime.now(timezone.utc)
    async with async_session_maker() as db:
        category = (await db.execute(select(JobCategory))).scalars().first()
        if not category:
            category = JobCategory(
                name="Pending Queue Test",
                slug=f"pending-queue-{uuid.uuid4().hex[:6]}",
                category_type="IT",
            )
            db.add(category)
            await db.flush()

        jobs = [
            Job(
                title=f"Pending Queue Vacancy {index}",
                slug=f"pending-queue-{uuid.uuid4().hex}",
                company_id=test_recruiter["company_id"],
                category_id=category.id,
                description=f"Complete description {index}",
                responsibilities=f"Responsibilities {index}",
                qualifications=f"Qualifications {index}",
                benefits=f"Benefits {index}",
                status="PENDING_APPROVAL",
                application_deadline=now - timedelta(days=1) if index % 2 else now + timedelta(days=1),
            )
            for index in range(34)
        ]
        db.add_all(jobs)
        await db.commit()
        job_ids = {job.id for job in jobs}

    response = await async_client.get(
        "/api/v1/admin/jobs/pending",
        headers=test_admin["headers"],
    )
    assert response.status_code == 200, response.text
    listed_jobs = response.json()
    by_id = {job["id"]: job for job in listed_jobs}
    assert job_ids.issubset(by_id)
    for job_id in job_ids:
        job = by_id[job_id]
        assert job["status"] == "PENDING_APPROVAL"
        assert job["description"].startswith("Complete description ")
        assert job["responsibilities"].startswith("Responsibilities ")
        assert job["qualifications"].startswith("Qualifications ")
        assert job["benefits"].startswith("Benefits ")

    stats = await async_client.get(
        "/api/v1/admin/dashboard/stats",
        headers=test_admin["headers"],
    )
    assert stats.status_code == 200, stats.text
    assert stats.json()["pending_jobs"] >= 34

    async with async_session_maker() as db:
        stored = (await db.execute(select(Job).where(Job.id.in_(job_ids)))).scalars().all()
        assert len(stored) == 34
        assert all(job.status == "PENDING_APPROVAL" for job in stored)
