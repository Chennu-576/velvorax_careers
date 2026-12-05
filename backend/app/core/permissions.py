from typing import List, Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User
from app.models.company import RecruiterProfile

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or session has expired.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Check header token first, then cookie token
    actual_token = token
    if not actual_token:
        actual_token = request.cookies.get("access_token")
        if actual_token and actual_token.startswith("Bearer "):
            actual_token = actual_token.replace("Bearer ", "")

    if not actual_token:
        raise credentials_exception

    payload = decode_token(actual_token)
    if payload is None:
        raise credentials_exception

    user_id: Optional[int] = payload.get("user_id")
    sub: Optional[str] = payload.get("sub")
    email: Optional[str] = payload.get("email")

    user: Optional[User] = None
    if isinstance(user_id, int):
        # 1. Local FastAPI token: user_id provided
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None or sub != user.email or (payload.get("role") and payload.get("role") != user.role):
            raise credentials_exception
    else:
        # 2. Supabase Auth token: sub is UUID string
        if not sub:
            raise credentials_exception

        # Check by supabase_uid or email
        stmt = select(User).where(User.supabase_uid == sub)
        user = (await db.execute(stmt)).scalar_one_or_none()
        if not user and email:
            stmt_email = select(User).where(User.email == email.lower().strip())
            user = (await db.execute(stmt_email)).scalar_one_or_none()
            if user:
                # Link supabase_uid for future fast lookups
                user.supabase_uid = sub
                await db.commit()
                await db.refresh(user)

        if not user:
            raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Please contact support."
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address has not been verified.",
        )

    return user

def require_roles(allowed_roles: List[str]):
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        # SUPER_ADMIN has access to everything
        if current_user.role == "SUPER_ADMIN":
            return current_user
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role in {allowed_roles}, your role is {current_user.role}."
            )
        return current_user
    return role_checker

require_admin = require_roles(["ADMIN", "SUPER_ADMIN"])
require_recruiter = require_roles(["RECRUITER", "ADMIN", "SUPER_ADMIN"])
require_candidate = require_roles(["CANDIDATE"])


async def require_approved_recruiter(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> User:
    if current_user.role in {"ADMIN", "SUPER_ADMIN"}:
        return current_user

    profile = (
        await db.execute(
            select(RecruiterProfile)
            .where(RecruiterProfile.user_id == current_user.id)
            .options(selectinload(RecruiterProfile.company))
        )
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recruiter profile not found. Complete your profile and submit for Admin verification.",
        )
    if not profile.company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No associated company found. Complete your company profile and submit for Admin verification.",
        )
    missing_parts = []
    if not profile.is_approved:
        missing_parts.append("recruiter profile approval")
    if not profile.company.is_verified:
        missing_parts.append("company verification")
    if missing_parts:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Job posting and ATS actions require {' and '.join(missing_parts)}. Please submit for Admin verification.",
        )
    return current_user
