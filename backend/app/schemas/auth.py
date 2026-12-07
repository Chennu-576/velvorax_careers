from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_bcrypt_password_length(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be no more than 72 UTF-8 bytes.")
    return password

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    role: Literal["Admin", "Recruiter/HR", "Candidate"] = Field(
        ..., description="Role selected on frontend"
    )

class CandidateRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = None
    whatsapp_consent: bool = False
    password: str = Field(..., min_length=8)
    confirm_password: str
    # Geographic IDs
    country_id: Optional[int] = None
    state_id: Optional[int] = None
    district_id: Optional[int] = None
    city_id: Optional[int] = None
    mandal_id: Optional[int] = None
    postal_code_id: Optional[int] = None
    # Text snapshots / fallbacks
    country: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    pin_code: Optional[str] = None
    terms_accepted: bool = True

    @field_validator("password", "confirm_password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        return validate_bcrypt_password_length(value)

class RecruiterRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    work_email: EmailStr
    phone: Optional[str] = None
    company_name: str = Field(..., min_length=2, max_length=150)
    company_website: Optional[str] = None
    company_location: Optional[str] = "Hyderabad, India"
    designation: Optional[str] = "Talent Acquisition Specialist"
    password: str = Field(..., min_length=8)
    confirm_password: str
    terms_accepted: bool = True

    @field_validator("password", "confirm_password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        return validate_bcrypt_password_length(value)

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool

    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user: UserResponse

class RegistrationResponse(BaseModel):
    message: str
    email: str
    is_verified: bool
    verification_required: bool
    verification_email_sent: bool = False

class VerifyEmailRequest(BaseModel):
    token: str

class ResendVerificationRequest(BaseModel):
    email: EmailStr

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)
    confirm_password: str

    @field_validator("new_password", "confirm_password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        return validate_bcrypt_password_length(value)
