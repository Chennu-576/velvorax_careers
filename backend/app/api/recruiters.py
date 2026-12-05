from typing import Optional, List, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, case, and_, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.permissions import require_recruiter
from app.models.user import User, AuditLog
from app.models.company import Company, RecruiterProfile
from app.models.job import Job
from app.models.application import Application, Interview
from app.schemas.job import JobResponse

router = APIRouter(prefix="/recruiters", tags=["Recruiter Portal"])


class RecruiterDashboardStats(BaseModel):
    email_verified: bool
    company_verified: bool
    recruiter_approved: bool
    job_posting_eligible: bool
    eligibility_missing_reasons: List[str] = []
    verification_status: str
    recruiter_verification_status: str
    recruiter_submitted_at: Optional[datetime] = None
    recruiter_rejection_reason: Optional[str] = None
    recruiter_info_request_message: Optional[str] = None
    company_verification_status: str
    company_submitted_at: Optional[datetime] = None
    company_rejection_reason: Optional[str] = None
    company_info_request_message: Optional[str] = None
    total_jobs: int
    published_jobs: int
    draft_jobs: int
    pending_approval_jobs: int
    rejected_jobs: int
    expired_jobs: int
    total_applicants: int
    shortlisted_candidates: int
    interviews_scheduled: int
    closed_positions: int


class RecruiterProfileResponse(BaseModel):
    id: int
    user_id: int
    company_id: Optional[int] = None
    full_name: str
    email: str
    designation: Optional[str] = None
    work_email: Optional[str] = None
    phone: Optional[str] = None
    is_approved: bool
    verification_status: str
    verification_submitted_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    info_request_message: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class RecruiterProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    designation: Optional[str] = Field(None, max_length=100)
    work_email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)


class CompanyUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    website: Optional[str] = Field(None, max_length=255)
    industry: Optional[str] = Field(None, max_length=100)
    company_size: Optional[str] = Field(None, max_length=50)
    headquarters: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = Field(None, max_length=500)
    verification_evidence_url: Optional[str] = Field(None, max_length=500)


class CompanyResponse(BaseModel):
    id: int
    name: str
    slug: str
    logo_url: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    headquarters: Optional[str] = None
    country: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    description: Optional[str] = None
    verification_evidence_url: Optional[str] = None
    is_verified: bool
    is_hiring_partner: bool
    verification_status: str
    verification_submitted_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    info_request_message: Optional[str] = None
    verification_notes: Optional[str] = None
    verified_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class VerificationSubmitPayload(BaseModel):
    notes: Optional[str] = Field(None, max_length=1000)
    verification_evidence_url: Optional[str] = Field(None, max_length=500)


def _derive_effective_status(flag: bool, raw_status: Optional[str]) -> str:
    if flag:
        return "APPROVED"
    if raw_status in {"PENDING", "REJECTED", "INFO_REQUIRED", "APPROVED", "NOT_SUBMITTED"}:
        return raw_status
    return "NOT_SUBMITTED"


@router.get("/dashboard", response_model=RecruiterDashboardStats)
async def get_recruiter_dashboard(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_stmt = (
        select(RecruiterProfile)
        .where(RecruiterProfile.user_id == current_user.id)
        .options(selectinload(RecruiterProfile.company))
    )
    rec_profile = (await db.execute(rec_stmt)).scalar_one_or_none()
    company = rec_profile.company if rec_profile else None

    email_verified = bool(current_user.is_verified)
    company_verified = bool(company and company.is_verified)
    recruiter_approved = bool(rec_profile and rec_profile.is_approved)
    job_posting_eligible = bool(
        current_user.is_active and email_verified and recruiter_approved and company_verified
    )

    missing_reasons: List[str] = []
    if not email_verified:
        missing_reasons.append("Verify your email address.")
    if not rec_profile:
        missing_reasons.append("Complete your recruiter profile.")
    elif not recruiter_approved:
        missing_reasons.append("Recruiter profile approval by Admin is pending.")
    if not company:
        missing_reasons.append("Associate and complete your company profile.")
    elif not company_verified:
        missing_reasons.append("Company verification by Admin is pending.")

    rec_status = _derive_effective_status(
        recruiter_approved, rec_profile.verification_status if rec_profile else None
    )
    comp_status = _derive_effective_status(
        company_verified, company.verification_status if company else None
    )

    if job_posting_eligible:
        overall_status = "Verified / Successful"
    elif "REJECTED" in {rec_status, comp_status}:
        overall_status = "Rejected"
    elif "INFO_REQUIRED" in {rec_status, comp_status}:
        overall_status = "Information Required"
    elif "PENDING" in {rec_status, comp_status}:
        overall_status = "Pending Admin Review"
    else:
        overall_status = "Not Submitted"

    company_id = rec_profile.company_id if rec_profile else None
    if not company_id:
        return RecruiterDashboardStats(
            email_verified=email_verified,
            company_verified=company_verified,
            recruiter_approved=recruiter_approved,
            job_posting_eligible=job_posting_eligible,
            eligibility_missing_reasons=missing_reasons,
            verification_status=overall_status,
            recruiter_verification_status=rec_status,
            recruiter_submitted_at=rec_profile.verification_submitted_at if rec_profile else None,
            recruiter_rejection_reason=rec_profile.rejection_reason if rec_profile else None,
            recruiter_info_request_message=rec_profile.info_request_message if rec_profile else None,
            company_verification_status=comp_status,
            company_submitted_at=None,
            company_rejection_reason=None,
            company_info_request_message=None,
            total_jobs=0,
            published_jobs=0,
            draft_jobs=0,
            pending_approval_jobs=0,
            rejected_jobs=0,
            expired_jobs=0,
            total_applicants=0,
            shortlisted_candidates=0,
            interviews_scheduled=0,
            closed_positions=0,
        )

    now = datetime.now(timezone.utc)
    non_expired = or_(Job.application_deadline.is_(None), Job.application_deadline > now)
    is_expired_expr = and_(Job.application_deadline.isnot(None), Job.application_deadline <= now)

    job_agg = (
        await db.execute(
            select(
                func.count(case((Job.status != "ARCHIVED", 1))).label("total_jobs"),
                func.count(case((and_(Job.status == "PUBLISHED", non_expired), 1))).label("published_jobs"),
                func.count(case((Job.status == "DRAFT", 1))).label("draft_jobs"),
                func.count(case((and_(Job.status == "PENDING_APPROVAL", non_expired), 1))).label("pending_jobs"),
                func.count(case((Job.status == "REJECTED", 1))).label("rejected_jobs"),
                func.count(case((and_(Job.status != "ARCHIVED", is_expired_expr), 1))).label("expired_jobs"),
                func.count(case((Job.status == "CLOSED", 1))).label("closed_jobs"),
            ).where(Job.company_id == company_id)
        )
    ).one()

    app_agg = (
        await db.execute(
            select(
                func.count(func.distinct(Application.id)).label("total_applicants"),
                func.count(
                    func.distinct(case((Application.status == "SHORTLISTED", Application.id)))
                ).label("shortlisted_candidates"),
            )
            .join(Job, Application.job_id == Job.id)
            .where(Job.company_id == company_id, Job.status != "ARCHIVED")
        )
    ).one()

    interviews_scheduled = (
        await db.execute(
            select(func.count(func.distinct(Interview.id)))
            .join(Application, Interview.application_id == Application.id)
            .join(Job, Application.job_id == Job.id)
            .where(
                Job.company_id == company_id,
                Job.status != "ARCHIVED",
                Interview.status == "SCHEDULED",
            )
        )
    ).scalar_one()

    return RecruiterDashboardStats(
        email_verified=email_verified,
        company_verified=company_verified,
        recruiter_approved=recruiter_approved,
        job_posting_eligible=job_posting_eligible,
        eligibility_missing_reasons=missing_reasons,
        verification_status=overall_status,
        recruiter_verification_status=rec_status,
        recruiter_submitted_at=rec_profile.verification_submitted_at if rec_profile else None,
        recruiter_rejection_reason=rec_profile.rejection_reason if rec_profile else None,
        recruiter_info_request_message=rec_profile.info_request_message if rec_profile else None,
        company_verification_status=comp_status,
        company_submitted_at=company.verification_submitted_at if company else None,
        company_rejection_reason=company.rejection_reason if company else None,
        company_info_request_message=company.info_request_message if company else None,
        total_jobs=job_agg.total_jobs or 0,
        published_jobs=job_agg.published_jobs or 0,
        draft_jobs=job_agg.draft_jobs or 0,
        pending_approval_jobs=job_agg.pending_jobs or 0,
        rejected_jobs=job_agg.rejected_jobs or 0,
        expired_jobs=job_agg.expired_jobs or 0,
        total_applicants=app_agg.total_applicants or 0,
        shortlisted_candidates=app_agg.shortlisted_candidates or 0,
        interviews_scheduled=interviews_scheduled or 0,
        closed_positions=job_agg.closed_jobs or 0,
    )


@router.get("/profile", response_model=Optional[RecruiterProfileResponse])
async def get_my_recruiter_profile(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_profile = (
        await db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if not rec_profile:
        return None
    return RecruiterProfileResponse(
        id=rec_profile.id,
        user_id=rec_profile.user_id,
        company_id=rec_profile.company_id,
        full_name=current_user.full_name,
        email=current_user.email,
        designation=rec_profile.designation,
        work_email=rec_profile.work_email,
        phone=rec_profile.phone or current_user.phone,
        is_approved=rec_profile.is_approved,
        verification_status=_derive_effective_status(
            rec_profile.is_approved, rec_profile.verification_status
        ),
        verification_submitted_at=rec_profile.verification_submitted_at,
        rejection_reason=rec_profile.rejection_reason,
        info_request_message=rec_profile.info_request_message,
        reviewed_at=rec_profile.reviewed_at,
    )


@router.put("/profile", response_model=RecruiterProfileResponse)
async def update_my_recruiter_profile(
    payload: RecruiterProfileUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_profile = (
        await db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if not rec_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter profile not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "full_name" in update_data and update_data["full_name"]:
        current_user.full_name = update_data["full_name"].strip()
    if "designation" in update_data:
        rec_profile.designation = update_data["designation"].strip() if update_data["designation"] else None
    if "work_email" in update_data:
        rec_profile.work_email = update_data["work_email"].strip() if update_data["work_email"] else None
    if "phone" in update_data:
        phone_val = update_data["phone"].strip() if update_data["phone"] else None
        rec_profile.phone = phone_val
        current_user.phone = phone_val

    rec_profile.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(rec_profile)
    await db.refresh(current_user)

    return RecruiterProfileResponse(
        id=rec_profile.id,
        user_id=rec_profile.user_id,
        company_id=rec_profile.company_id,
        full_name=current_user.full_name,
        email=current_user.email,
        designation=rec_profile.designation,
        work_email=rec_profile.work_email,
        phone=rec_profile.phone or current_user.phone,
        is_approved=rec_profile.is_approved,
        verification_status=_derive_effective_status(
            rec_profile.is_approved, rec_profile.verification_status
        ),
        verification_submitted_at=rec_profile.verification_submitted_at,
        rejection_reason=rec_profile.rejection_reason,
        info_request_message=rec_profile.info_request_message,
        reviewed_at=rec_profile.reviewed_at,
    )


@router.get("/company", response_model=Optional[CompanyResponse])
async def get_my_company(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_stmt = select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id)
    rec_profile = (await db.execute(rec_stmt)).scalar_one_or_none()
    if not rec_profile or not rec_profile.company_id:
        return None

    comp_stmt = select(Company).where(Company.id == rec_profile.company_id)
    comp = (await db.execute(comp_stmt)).scalar_one_or_none()
    if not comp:
        return None
    return CompanyResponse.model_validate(comp)


@router.put("/company", response_model=CompanyResponse)
async def update_my_company(
    payload: CompanyUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_stmt = select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id)
    rec_profile = (await db.execute(rec_stmt)).scalar_one_or_none()
    if not rec_profile or not rec_profile.company_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found for recruiter.")

    comp_stmt = select(Company).where(Company.id == rec_profile.company_id)
    comp = (await db.execute(comp_stmt)).scalar_one_or_none()
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        if isinstance(val, str):
            val = val.strip() or None
        setattr(comp, field, val)

    comp.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(comp)
    return CompanyResponse.model_validate(comp)


@router.post("/verification/submit")
async def submit_for_admin_verification(
    payload: Optional[VerificationSubmitPayload] = None,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email address before submitting for Admin verification.",
        )

    rec_profile = (
        await db.execute(
            select(RecruiterProfile)
            .where(RecruiterProfile.user_id == current_user.id)
            .options(selectinload(RecruiterProfile.company))
        )
    ).scalar_one_or_none()
    if not rec_profile or not rec_profile.company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recruiter and company profiles must be created before submitting verification.",
        )

    comp = rec_profile.company
    missing_fields: List[str] = []
    if not current_user.full_name or len(current_user.full_name.strip()) < 2:
        missing_fields.append("Full name")
    if not rec_profile.designation or not rec_profile.designation.strip():
        missing_fields.append("Your designation")
    if not comp.name or not comp.name.strip():
        missing_fields.append("Company name")
    if not (comp.industry or comp.website or comp.headquarters or comp.city):
        missing_fields.append("Company industry, website, or location")

    if missing_fields:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Please complete required profile information before submitting: {', '.join(missing_fields)}.",
        )

    rec_eff = _derive_effective_status(rec_profile.is_approved, rec_profile.verification_status)
    comp_eff = _derive_effective_status(comp.is_verified, comp.verification_status)

    if rec_eff == "APPROVED" and comp_eff == "APPROVED":
        return {
            "message": "Your recruiter profile and company are already verified.",
            "recruiter_verification_status": "APPROVED",
            "company_verification_status": "APPROVED",
            "submitted_at": rec_profile.verification_submitted_at,
        }

    if rec_eff == "PENDING" and (comp_eff in {"PENDING", "APPROVED"}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A verification request is already pending Admin review.",
        )

    now = datetime.now(timezone.utc)
    if payload and payload.verification_evidence_url:
        comp.verification_evidence_url = payload.verification_evidence_url.strip()

    if rec_eff != "APPROVED":
        rec_profile.verification_status = "PENDING"
        rec_profile.verification_submitted_at = now
        rec_profile.rejection_reason = None
        rec_profile.info_request_message = None

    if comp_eff != "APPROVED" and comp_eff != "PENDING":
        comp.verification_status = "PENDING"
        comp.verification_submitted_at = now
        comp.rejection_reason = None
        comp.info_request_message = None

    note_suffix = f" Notes: {payload.notes.strip()}" if payload and payload.notes else ""
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="SUBMIT_VERIFICATION_REQUEST",
            resource="RECRUITERS",
            details=(
                f"Recruiter '{current_user.email}' submitted profile (ID {rec_profile.id}) "
                f"and company '{comp.name}' (ID {comp.id}) for Admin verification.{note_suffix}"
            ),
        )
    )
    await db.commit()

    return {
        "message": "Verification request submitted for Admin review.",
        "recruiter_verification_status": rec_profile.verification_status,
        "company_verification_status": comp.verification_status,
        "submitted_at": now,
    }


@router.get("/jobs", response_model=List[JobResponse])
async def get_my_company_jobs(
    include_archived: bool = Query(False),
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Any:
    rec_stmt = select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id)
    rec_profile = (await db.execute(rec_stmt)).scalar_one_or_none()
    if not rec_profile or not rec_profile.company_id:
        return []

    conditions = [Job.company_id == rec_profile.company_id]
    if not include_archived:
        conditions.append(Job.status != "ARCHIVED")

    stmt = (
        select(Job)
        .where(and_(*conditions))
        .options(
            selectinload(Job.company),
            selectinload(Job.category),
            selectinload(Job.skills),
        )
        .order_by(Job.created_at.desc())
    )
    jobs = (await db.execute(stmt)).scalars().all()
    return [JobResponse.model_validate(j) for j in jobs]
