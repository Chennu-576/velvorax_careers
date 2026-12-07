from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class WhatsAppConsentRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=32)
    consent_source: str = "candidate_dashboard"


class WhatsAppConsentResponse(BaseModel):
    phone_number: str
    is_opted_in: bool
    consent_source: Optional[str] = None
    consent_timestamp: Optional[datetime] = None
    consent_revoked_at: Optional[datetime] = None


class WhatsAppSettingsResponse(BaseModel):
    phone_number: Optional[str] = None
    consent_status: bool = False
    application_confirmation_enabled: bool = True
    application_status_updates_enabled: bool = True
    marketing_messages_enabled: bool = False
    last_consent_update: Optional[datetime] = None


class WhatsAppSettingsUpdate(BaseModel):
    phone_number: Optional[str] = Field(default=None, min_length=8, max_length=32)
    application_confirmation_enabled: Optional[bool] = None
    application_status_updates_enabled: Optional[bool] = None
    marketing_messages_enabled: Optional[bool] = None
