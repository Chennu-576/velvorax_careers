from typing import Optional, List, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy import select, func, case, desc, and_, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.permissions import require_admin
from app.models.user import User, AuditLog
from app.models.candidate import CandidateProfile
from app.models.company import Company, RecruiterProfile
from app.models.job import Job
from app.models.application import Application, Interview
from app.models.employer_request import EmployerHiringRequest
from app.models.training import TrainingEnrollment
from app.models.finance import Invoice
from app.models.commerce_payment import CommercePayment
from app.models.cms import CMSContent, PlatformSetting
from app.services.email_service import EmailService
from app.schemas.auth import UserResponse
from app.schemas.job import JobResponse
from app.schemas.cms import CMSContentResponse, CMSContentUpdate

router = APIRouter(prefix="/admin", tags=["Admin Portal"])


async def _notify_job_creator(
    job: Job,
    reason: Optional[str],
    db: AsyncSession,
) -> None:
    if not job.created_by_recruiter_id:
        return
    recruiter_email = await db.scalar(
        select(User.email)
        .join(RecruiterProfile, RecruiterProfile.user_id == User.id)
        .where(RecruiterProfile.id == job.created_by_recruiter_id)
    )
    if recruiter_email:
        await EmailService.send_job_status_notification(
            recruiter_email, job.title, job.status, reason
        )


class AdminDashboardStats(BaseModel):
    total_users: int
    total_candidates: int
    total_recruiters: int
    verified_recruiters: int
    pending_recruiter_approvals: int
    rejected_recruiters: int
    total_companies: int
    verified_companies: int
    pending_company_verifications: int
    rejected_companies: int
    total_jobs: int
    published_jobs: int
    pending_jobs: int
    rejected_jobs: int
    expired_jobs: int
    total_applications: int
    total_interviews: int
    employer_requests: int
    training_enrollments: int
    total_invoiced_amount: float
    total_successful_payment_amount: float
    successful_payment_count: int
    candidate_credit_purchase_count: int
    recruiter_job_payment_count: int
    pending_payment_count: int
    failed_payment_count: int

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    action: str
    resource: str
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class VerificationDecisionRequest(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT, or REQUEST_INFO")
    reason: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=2000)
    is_hiring_partner: Optional[bool] = None

class CompanyAdminView(BaseModel):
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
    verification_notes: Optional[str] = None
    verification_status: str = "NOT_SUBMITTED"
    verification_submitted_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    info_request_message: Optional[str] = None
    verified_at: Optional[datetime] = None
    is_verified: bool
    is_hiring_partner: bool
    created_at: datetime

    class Config:
        from_attributes = True


class RecruiterAdminView(BaseModel):
    id: int
    user_id: int
    company_id: Optional[int] = None
    company_name: Optional[str] = None
    company_is_verified: bool
    company_verification_status: str = "NOT_SUBMITTED"
    full_name: str
    email: str
    phone: Optional[str] = None
    designation: Optional[str] = None
    work_email: Optional[str] = None
    is_active: bool
    is_verified: bool
    is_approved: bool
    verification_status: str = "NOT_SUBMITTED"
    verification_submitted_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    info_request_message: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime


def _effective_status(flag: bool, raw_status: Optional[str]) -> str:
    if flag:
        return "APPROVED"
    if raw_status in {"PENDING", "REJECTED", "INFO_REQUIRED", "APPROVED", "NOT_SUBMITTED"}:
        return raw_status
    return "NOT_SUBMITTED"


@router.get("/dashboard/stats", response_model=AdminDashboardStats)
async def get_admin_dashboard_stats(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    now = datetime.now(timezone.utc)
    non_expired = or_(Job.application_deadline.is_(None), Job.application_deadline > now)
    expired_expr = and_(Job.application_deadline.isnot(None), Job.application_deadline <= now)

    user_agg = (
        await db.execute(
            select(
                func.count(User.id).label("total_users"),
                func.count(case((User.role == "CANDIDATE", 1))).label("total_candidates"),
                func.count(case((User.role == "RECRUITER", 1))).label("total_recruiters"),
            )
        )
    ).one()

    rec_agg = (
        await db.execute(
            select(
                func.count(case((RecruiterProfile.is_approved == True, 1))).label("verified_recruiters"),
                func.count(
                    case((and_(RecruiterProfile.is_approved == False, RecruiterProfile.verification_status == "PENDING"), 1))
                ).label("pending_recruiters"),
                func.count(
                    case((and_(RecruiterProfile.is_approved == False, RecruiterProfile.verification_status == "REJECTED"), 1))
                ).label("rejected_recruiters"),
            )
        )
    ).one()

    comp_agg = (
        await db.execute(
            select(
                func.count(Company.id).label("total_companies"),
                func.count(case((Company.is_verified == True, 1))).label("verified_companies"),
                func.count(
                    case((and_(Company.is_verified == False, Company.verification_status == "PENDING"), 1))
                ).label("pending_companies"),
                func.count(
                    case((and_(Company.is_verified == False, Company.verification_status == "REJECTED"), 1))
                ).label("rejected_companies"),
            )
        )
    ).one()

    job_agg = (
        await db.execute(
            select(
                func.count(case((Job.status != "ARCHIVED", 1))).label("total_jobs"),
                func.count(case((and_(Job.status == "PUBLISHED", non_expired), 1))).label("published_jobs"),
                func.count(case((Job.status == "PENDING_APPROVAL", 1))).label("pending_jobs"),
                func.count(case((Job.status == "REJECTED", 1))).label("rejected_jobs"),
                func.count(case((and_(Job.status != "ARCHIVED", expired_expr), 1))).label("expired_jobs"),
            )
        )
    ).one()

    total_applications = (await db.execute(select(func.count(Application.id)))).scalar_one()
    total_interviews = (await db.execute(select(func.count(Interview.id)))).scalar_one()
    employer_requests = (await db.execute(select(func.count(EmployerHiringRequest.id)))).scalar_one()
    training_enrollments = (await db.execute(select(func.count(TrainingEnrollment.id)))).scalar_one()
    total_invoiced = (await db.execute(select(func.coalesce(func.sum(Invoice.total_amount), 0.0)))).scalar_one()
    payment_agg = (
        await db.execute(
            select(
                func.count(case((CommercePayment.status == "CAPTURED", 1))).label("successful_count"),
                func.coalesce(
                    func.sum(case((CommercePayment.status == "CAPTURED", CommercePayment.amount_paise), else_=0)),
                    0,
                ).label("successful_amount_paise"),
                func.count(
                    case((and_(CommercePayment.status == "CAPTURED", CommercePayment.purpose == "CANDIDATE_CREDITS"), 1))
                ).label("candidate_credit_purchases"),
                func.count(
                    case((and_(CommercePayment.status == "CAPTURED", CommercePayment.purpose == "JOB_POSTING"), 1))
                ).label("recruiter_job_payments"),
                func.count(
                    case((CommercePayment.status.in_(["CREATED", "AUTHORIZED"]), 1))
                ).label("pending_payments"),
                func.count(case((CommercePayment.status == "FAILED", 1))).label("failed_payments"),
            )
        )
    ).one()

    return AdminDashboardStats(
        total_users=user_agg.total_users or 0,
        total_candidates=user_agg.total_candidates or 0,
        total_recruiters=user_agg.total_recruiters or 0,
        verified_recruiters=rec_agg.verified_recruiters or 0,
        pending_recruiter_approvals=rec_agg.pending_recruiters or 0,
        rejected_recruiters=rec_agg.rejected_recruiters or 0,
        total_companies=comp_agg.total_companies or 0,
        verified_companies=comp_agg.verified_companies or 0,
        pending_company_verifications=comp_agg.pending_companies or 0,
        rejected_companies=comp_agg.rejected_companies or 0,
        total_jobs=job_agg.total_jobs or 0,
        published_jobs=job_agg.published_jobs or 0,
        pending_jobs=job_agg.pending_jobs or 0,
        rejected_jobs=job_agg.rejected_jobs or 0,
        expired_jobs=job_agg.expired_jobs or 0,
        total_applications=total_applications,
        total_interviews=total_interviews,
        employer_requests=employer_requests,
        training_enrollments=training_enrollments,
        total_invoiced_amount=total_invoiced,
        total_successful_payment_amount=(payment_agg.successful_amount_paise or 0) / 100,
        successful_payment_count=payment_agg.successful_count or 0,
        candidate_credit_purchase_count=payment_agg.candidate_credit_purchases or 0,
        recruiter_job_payment_count=payment_agg.recruiter_job_payments or 0,
        pending_payment_count=payment_agg.pending_payments or 0,
        failed_payment_count=payment_agg.failed_payments or 0,
    )

# Users
@router.get("/users", response_model=List[UserResponse])
async def list_users(
    role: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    conditions = []
    if role:
        conditions.append(User.role == role.upper())
    stmt = select(User).where(and_(*conditions)).order_by(desc(User.created_at))
    users = (await db.execute(stmt)).scalars().all()
    return [UserResponse.model_validate(u) for u in users]

@router.patch("/users/{user_id}/status")
async def toggle_user_status(
    user_id: int,
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if is_active is not None:
        user.is_active = is_active

    audit = AuditLog(
        user_id=current_user.id,
        action="UPDATE_USER_STATUS",
        resource="USERS",
        details=f"Admin updated User ID {user_id}: active={user.is_active}"
    )
    db.add(audit)
    await db.commit()
    return {"message": "User status updated successfully."}

# Companies
@router.get("/companies", response_model=List[CompanyAdminView])
async def list_companies(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    stmt = select(Company).order_by(desc(Company.created_at))
    comps = (await db.execute(stmt)).scalars().all()
    return [CompanyAdminView.model_validate(c) for c in comps]


@router.get("/recruiters", response_model=List[RecruiterAdminView])
async def list_recruiters(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Any:
    profiles = (
        await db.execute(
            select(RecruiterProfile)
            .options(
                selectinload(RecruiterProfile.user),
                selectinload(RecruiterProfile.company),
            )
            .order_by(desc(RecruiterProfile.created_at))
        )
    ).scalars().all()
    return [
        RecruiterAdminView(
            id=profile.id,
            user_id=profile.user_id,
            company_id=profile.company_id,
            company_name=profile.company.name if profile.company else None,
            company_is_verified=bool(profile.company and profile.company.is_verified),
            company_verification_status=_effective_status(
                bool(profile.company and profile.company.is_verified),
                profile.company.verification_status if profile.company else None,
            ),
            full_name=profile.user.full_name,
            email=profile.user.email,
            phone=profile.phone or profile.user.phone,
            designation=profile.designation,
            work_email=profile.work_email,
            is_active=profile.user.is_active,
            is_verified=profile.user.is_verified,
            is_approved=profile.is_approved,
            verification_status=_effective_status(profile.is_approved, profile.verification_status),
            verification_submitted_at=profile.verification_submitted_at,
            rejection_reason=profile.rejection_reason,
            info_request_message=profile.info_request_message,
            reviewed_at=profile.reviewed_at,
            created_at=profile.created_at,
        )
        for profile in profiles
    ]


@router.patch("/recruiters/{recruiter_profile_id}/approval")
async def set_recruiter_approval(
    recruiter_profile_id: int,
    is_approved: Optional[bool] = Query(None),
    payload: Optional[VerificationDecisionRequest] = Body(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Any:
    profile = (
        await db.execute(
            select(RecruiterProfile)
            .where(RecruiterProfile.id == recruiter_profile_id)
            .options(
                selectinload(RecruiterProfile.user),
                selectinload(RecruiterProfile.company),
            )
        )
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recruiter profile not found.",
        )

    if payload is not None:
        action = payload.action.strip().upper()
        reason_text = (payload.reason or payload.notes or "").strip()
    elif is_approved is not None:
        action = "APPROVE" if is_approved else "REJECT"
        reason_text = ""
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either is_approved query parameter or decision action payload.",
        )

    if action not in {"APPROVE", "REJECT", "REQUEST_INFO"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Must be APPROVE, REJECT, or REQUEST_INFO.",
        )

    now = datetime.now(timezone.utc)
    if action == "APPROVE":
        if not profile.user.is_active or not profile.user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Recruiter account must be active and email-verified before approval.",
            )
        profile.is_approved = True
        profile.verification_status = "APPROVED"
        profile.rejection_reason = None
        profile.info_request_message = None
    elif action == "REJECT":
        if payload is not None and len(reason_text) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A rejection reason (at least 3 characters) is required.",
            )
        profile.is_approved = False
        profile.verification_status = "REJECTED"
        profile.rejection_reason = reason_text or "Rejected by administrator."
        profile.info_request_message = None
    else:  # REQUEST_INFO
        if len(reason_text) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please specify what additional information is required.",
            )
        profile.is_approved = False
        profile.verification_status = "INFO_REQUIRED"
        profile.info_request_message = reason_text
        profile.rejection_reason = None

    profile.reviewed_at = now
    profile.reviewed_by_user_id = current_user.id

    db.add(
        AuditLog(
            user_id=current_user.id,
            action=f"RECRUITER_VERIFICATION_{action}",
            resource="RECRUITERS",
            details=(
                f"Admin {action} recruiter profile {profile.id} ({profile.user.email})."
                + (f" Reason/Notes: {reason_text}" if reason_text else "")
            ),
        )
    )
    await db.commit()
    return {
        "message": f"Recruiter verification updated ({profile.verification_status}).",
        "is_approved": profile.is_approved,
        "verification_status": profile.verification_status,
    }


@router.patch("/companies/{company_id}/verify")
async def verify_company(
    company_id: int,
    is_verified: Optional[bool] = Query(None),
    is_hiring_partner: Optional[bool] = Query(None),
    verification_notes: Optional[str] = Query(None, max_length=2000),
    payload: Optional[VerificationDecisionRequest] = Body(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Any:
    comp = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")

    if payload is not None:
        action = payload.action.strip().upper()
        reason_text = (payload.reason or "").strip()
        notes_text = (payload.notes or verification_notes or "").strip()
        partner_flag = payload.is_hiring_partner if payload.is_hiring_partner is not None else is_hiring_partner
    elif is_verified is not None:
        action = "APPROVE" if is_verified else "REJECT"
        notes_text = verification_notes.strip() if verification_notes else ""
        reason_text = notes_text
        partner_flag = is_hiring_partner
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either is_verified query parameter or decision action payload.",
        )

    if action not in {"APPROVE", "REJECT", "REQUEST_INFO"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Must be APPROVE, REJECT, or REQUEST_INFO.",
        )

    now = datetime.now(timezone.utc)
    if action == "APPROVE":
        comp.is_verified = True
        comp.verification_status = "APPROVED"
        comp.rejection_reason = None
        comp.info_request_message = None
        comp.verified_at = now
        comp.verified_by_user_id = current_user.id
        comp.verification_notes = notes_text or comp.verification_notes
    elif action == "REJECT":
        if payload is not None and len(reason_text) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A rejection reason (at least 3 characters) is required.",
            )
        comp.is_verified = False
        comp.verification_status = "REJECTED"
        comp.rejection_reason = reason_text or "Rejected by administrator."
        comp.info_request_message = None
        comp.verified_at = None
        comp.verified_by_user_id = None
        if notes_text:
            comp.verification_notes = notes_text
    else:  # REQUEST_INFO
        if len(reason_text) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please specify what additional company information is required.",
            )
        comp.is_verified = False
        comp.verification_status = "INFO_REQUIRED"
        comp.info_request_message = reason_text
        comp.rejection_reason = None
        comp.verified_at = None
        comp.verified_by_user_id = None
        if notes_text:
            comp.verification_notes = notes_text

    if partner_flag is not None:
        comp.is_hiring_partner = partner_flag

    db.add(
        AuditLog(
            user_id=current_user.id,
            action=f"COMPANY_VERIFICATION_{action}",
            resource="COMPANIES",
            details=(
                f"Admin {action} Company '{comp.name}' (ID {comp.id}): "
                f"verified={comp.is_verified}, status={comp.verification_status}"
                + (f". Reason: {reason_text}" if reason_text else "")
            ),
        )
    )
    await db.commit()
    return {
        "message": f"Company '{comp.name}' verification updated ({comp.verification_status}).",
        "is_verified": comp.is_verified,
        "verification_status": comp.verification_status,
    }

class JobRejectRequest(BaseModel):
    reason: str

# Job Moderation
@router.get("/jobs", response_model=List[JobResponse])
async def list_admin_jobs(
    status_filter: Optional[str] = Query(None),
    include_archived: bool = Query(False),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Any:
    conditions = []
    if not include_archived:
        conditions.append(Job.status != "ARCHIVED")
    if status_filter:
        conditions.append(Job.status == status_filter.upper())

    stmt = (
        select(Job)
        .where(and_(*conditions))
        .options(
            selectinload(Job.company),
            selectinload(Job.category),
            selectinload(Job.skills),
        )
        .order_by(desc(Job.created_at))
        .limit(limit)
    )
    jobs = (await db.execute(stmt)).scalars().all()
    return [JobResponse.model_validate(j) for j in jobs]


@router.get("/jobs/pending", response_model=List[JobResponse])
async def list_pending_jobs(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    stmt = (
        select(Job)
        .where(Job.status == "PENDING_APPROVAL")
        .options(
            selectinload(Job.company),
            selectinload(Job.category),
            selectinload(Job.skills)
        )
        .order_by(desc(Job.created_at))
    )
    jobs = (await db.execute(stmt)).scalars().all()
    return [JobResponse.model_validate(j) for j in jobs]

@router.post("/jobs/{job_id}/approve")
async def approve_job(
    job_id: int,
    is_featured: Optional[bool] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    stmt = (
        select(Job)
        .where(Job.id == job_id)
        .options(
            selectinload(Job.company),
            selectinload(Job.category),
            selectinload(Job.skills)
        )
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    if not job.company or not job.company.is_verified:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Verify the employer company before approving its jobs."
        )
    if job.application_deadline and job.application_deadline <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot approve or publish an expired vacancy.",
        )

    job.status = "PUBLISHED"
    job.rejection_reason = None
    job.approved_by_admin_id = current_user.id
    job.approved_at = datetime.now(timezone.utc)
    if is_featured is not None:
        job.is_featured = is_featured

    audit = AuditLog(
        user_id=current_user.id,
        action="APPROVE_JOB",
        resource="JOBS",
        details=f"Admin {current_user.email} approved job '{job.title}' (ID {job.id}) to PUBLISHED status."
    )
    db.add(audit)
    await db.commit()
    await _notify_job_creator(job, None, db)
    await db.refresh(job)
    return {"message": f"Job '{job.title}' has been successfully approved and published.", "status": "PUBLISHED"}

@router.post("/jobs/{job_id}/reject")
async def reject_job(
    job_id: int,
    payload: JobRejectRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    if not payload.reason or len(payload.reason.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A clear and specific rejection reason is mandatory when rejecting a vacancy."
        )

    stmt = (
        select(Job)
        .where(Job.id == job_id)
        .options(
            selectinload(Job.company),
            selectinload(Job.category),
            selectinload(Job.skills)
        )
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    job.status = "REJECTED"
    job.rejection_reason = payload.reason.strip()
    job.approved_by_admin_id = None
    job.approved_at = None

    audit = AuditLog(
        user_id=current_user.id,
        action="REJECT_JOB",
        resource="JOBS",
        details=f"Admin {current_user.email} rejected job '{job.title}' (ID {job.id}). Reason: {job.rejection_reason}"
    )
    db.add(audit)
    await db.commit()
    await _notify_job_creator(job, job.rejection_reason, db)
    await db.refresh(job)
    return {"message": f"Job '{job.title}' was rejected.", "status": "REJECTED", "rejection_reason": job.rejection_reason}

@router.patch("/jobs/{job_id}/moderate")
async def moderate_job(
    job_id: int,
    status_val: str = Query(..., description="PUBLISHED, REJECTED, PAUSED, CLOSED"),
    is_featured: Optional[bool] = Query(None),
    rejection_reason: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    new_status = status_val.upper()
    if new_status == "PUBLISHED" and job.application_deadline and job.application_deadline <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot approve or publish an expired vacancy.",
        )
    if new_status == "REJECTED" and not rejection_reason:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="rejection_reason is mandatory when rejecting.")

    job.status = new_status
    if new_status == "PUBLISHED":
        job.approved_by_admin_id = current_user.id
        job.approved_at = datetime.now(timezone.utc)
        job.rejection_reason = None
    elif new_status == "REJECTED":
        job.rejection_reason = rejection_reason

    if is_featured is not None:
        job.is_featured = is_featured

    audit = AuditLog(
        user_id=current_user.id,
        action="MODERATE_JOB",
        resource="JOBS",
        details=f"Admin moderated Job ID {job.id}: status={job.status}, featured={job.is_featured}"
    )
    db.add(audit)
    await db.commit()
    await _notify_job_creator(
        job,
        job.rejection_reason if job.status == "REJECTED" else None,
        db,
    )
    return {"message": f"Job moderation updated to {job.status}."}

# Audit Logs
@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> Any:
    stmt = select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)
    logs = (await db.execute(stmt)).scalars().all()
    return [AuditLogResponse.model_validate(l) for l in logs]


# ─────────────────────────────────────────────────────────────────────────────
# ADMIN ACCOUNT CREDENTIAL MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────
import re

class AdminPasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str

class AdminEmailChangeRequest(BaseModel):
    current_password: str
    new_email: str

def _validate_password_strength(password: str) -> None:
    """Enforce minimum password quality rules."""
    if len(password) < 8:
        raise HTTPException(status_code=422, detail="New password must be at least 8 characters.")
    if not re.search(r"[A-Z]", password):
        raise HTTPException(status_code=422, detail="New password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise HTTPException(status_code=422, detail="New password must contain at least one lowercase letter.")
    if not re.search(r"[0-9]", password):
        raise HTTPException(status_code=422, detail="New password must contain at least one digit.")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?`~]", password):
        raise HTTPException(status_code=422, detail="New password must contain at least one special character.")


@router.put("/account/password", status_code=200)
async def change_admin_password(
    payload: AdminPasswordChangeRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """
    Self-service admin password change.
    Verifies the current bcrypt password, enforces strength policy on the new one,
    rehashes, persists, and writes an audit log entry.
    """
    from app.core.security import verify_password, get_password_hash

    # 1. Verify current password
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect."
        )

    # 2. Reject if same as current
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password must differ from your current password."
        )

    # 3. Enforce strength policy
    _validate_password_strength(payload.new_password)

    # 4. Hash and persist
    current_user.hashed_password = get_password_hash(payload.new_password)
    db.add(current_user)

    # 5. Audit log
    audit = AuditLog(
        user_id=current_user.id,
        action="ADMIN_PASSWORD_CHANGED",
        resource="users",
        details=f"Admin (id={current_user.id}) changed their account password.",
        created_at=datetime.now(timezone.utc)
    )
    db.add(audit)
    await db.commit()

    return {"message": "Password updated successfully."}


@router.put("/account/email", status_code=200)
async def change_admin_email(
    payload: AdminEmailChangeRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """
    Self-service admin e-mail change.
    Verifies bcrypt password, checks e-mail uniqueness, updates, and writes audit log.
    """
    from app.core.security import verify_password

    # 1. Verify current password
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect."
        )

    new_email = payload.new_email.strip().lower()

    # 2. Basic e-mail format check
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", new_email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid email format."
        )

    # 3. Reject if same as current
    if new_email == current_user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New email must differ from your current email."
        )

    # 4. Uniqueness check
    existing = (await db.execute(
        select(User).where(User.email == new_email)
    )).scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email address is already registered to another account."
        )

    # 5. Update and persist
    old_email = current_user.email
    current_user.email = new_email
    db.add(current_user)

    # 6. Audit log
    audit = AuditLog(
        user_id=current_user.id,
        action="ADMIN_EMAIL_CHANGED",
        resource="users",
        details=f"Admin (id={current_user.id}) changed email from {old_email} to {new_email}.",
        created_at=datetime.now(timezone.utc)
    )
    db.add(audit)
    await db.commit()

    return {"message": "Email updated successfully.", "new_email": new_email}
