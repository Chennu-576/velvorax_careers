from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Query, status
from sqlalchemy import desc, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import get_current_user, require_admin
from app.core.config import settings
from app.models.user import User
from app.models.whatsapp import (
    WhatsAppConsent,
    WhatsAppMessage,
    WhatsAppNotificationSettings,
    WhatsAppOutbox,
)
from app.schemas.whatsapp import (
    WhatsAppConsentRequest,
    WhatsAppConsentResponse,
    WhatsAppSettingsResponse,
    WhatsAppSettingsUpdate,
)
from app.services.whatsapp_service import normalize_e164, get_or_create_settings


router = APIRouter(tags=["WhatsApp Notifications"])


@router.get("/whatsapp/consent", response_model=Optional[WhatsAppConsentResponse])
async def get_consent(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == current_user.id))
    consent = result.scalar_one_or_none()
    if not consent:
        return None
    return WhatsAppConsentResponse.model_validate(consent)


@router.post("/whatsapp/consent", response_model=WhatsAppConsentResponse)
async def opt_in(
    payload: WhatsAppConsentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    phone = normalize_e164(payload.phone_number)
    if not phone:
        raise HTTPException(status_code=400, detail="Enter a valid international phone number starting with +.")

    result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == current_user.id))
    consent = result.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if consent:
        consent.phone_number = phone
        consent.is_opted_in = True
        consent.consent_source = payload.consent_source
        consent.consent_timestamp = now
        consent.consent_revoked_at = None
        consent.updated_at = now
    else:
        consent = WhatsAppConsent(
            user_id=current_user.id,
            phone_number=phone,
            is_opted_in=True,
            consent_source=payload.consent_source,
            consent_timestamp=now,
        )
        db.add(consent)

    current_user.phone = phone
    await get_or_create_settings(db, current_user.id)
    await db.commit()
    await db.refresh(consent)
    return WhatsAppConsentResponse.model_validate(consent)


@router.delete("/whatsapp/consent")
async def revoke_consent(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == current_user.id))
    consent = result.scalar_one_or_none()
    if consent:
        now = datetime.now(timezone.utc)
        consent.is_opted_in = False
        consent.consent_revoked_at = now
        consent.updated_at = now
        await db.commit()
    return {"message": "WhatsApp notifications have been disabled."}


@router.get("/whatsapp/settings", response_model=WhatsAppSettingsResponse)
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    consent_result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == current_user.id))
    consent = consent_result.scalar_one_or_none()
    settings_row = await get_or_create_settings(db, current_user.id)
    await db.commit()
    return WhatsAppSettingsResponse(
        phone_number=consent.phone_number if consent else (current_user.phone or None),
        consent_status=bool(consent and consent.is_opted_in),
        application_confirmation_enabled=settings_row.application_confirmation_enabled,
        application_status_updates_enabled=settings_row.application_status_updates_enabled,
        marketing_messages_enabled=settings_row.marketing_messages_enabled,
        last_consent_update=(
            consent.updated_at if consent else None
        ),
    )


@router.patch("/whatsapp/settings", response_model=WhatsAppSettingsResponse)
async def update_settings(
    payload: WhatsAppSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    settings_row = await get_or_create_settings(db, current_user.id)
    if payload.application_confirmation_enabled is not None:
        settings_row.application_confirmation_enabled = payload.application_confirmation_enabled
    if payload.application_status_updates_enabled is not None:
        settings_row.application_status_updates_enabled = payload.application_status_updates_enabled
    if payload.marketing_messages_enabled is not None:
        settings_row.marketing_messages_enabled = payload.marketing_messages_enabled

    consent_result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == current_user.id))
    consent = consent_result.scalar_one_or_none()
    if payload.phone_number is not None:
        phone = normalize_e164(payload.phone_number)
        if not phone:
            raise HTTPException(status_code=400, detail="Enter a valid international phone number starting with +.")
        if consent:
            consent.phone_number = phone
            consent.updated_at = datetime.now(timezone.utc)
        current_user.phone = phone

    await db.commit()
    return await get_settings(current_user=current_user, db=db)


@router.get("/whatsapp/messages")
async def list_messages(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
):
    result = await db.execute(
        select(WhatsAppMessage)
        .where(WhatsAppMessage.user_id == current_user.id)
        .order_by(desc(WhatsAppMessage.created_at))
        .limit(limit)
    )
    messages = result.scalars().all()
    return [
        {
            "id": item.id,
            "application_id": item.application_id,
            "message_type": item.message_type,
            "template_name": item.template_name,
            "delivery_status": item.delivery_status,
            "sent_at": item.sent_at,
            "delivered_at": item.delivered_at,
            "read_at": item.read_at,
            "failed_at": item.failed_at,
            "created_at": item.created_at,
        }
        for item in messages
    ]


@router.get("/admin/whatsapp/overview")
async def whatsapp_overview(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    total = await db.scalar(select(func.count()).select_from(WhatsAppMessage))
    opted_in = await db.scalar(
        select(func.count()).select_from(WhatsAppConsent).where(WhatsAppConsent.is_opted_in.is_(True))
    )
    pending = await db.scalar(
        select(func.count()).select_from(WhatsAppOutbox).where(WhatsAppOutbox.status.in_(["queued", "processing", "retry"]))
    )
    status_counts = {}
    for status_name in ("sent", "delivered", "read", "failed"):
        status_counts[status_name] = await db.scalar(
            select(func.count()).select_from(WhatsAppMessage).where(
                WhatsAppMessage.delivery_status == status_name
            )
        ) or 0
    return {
        "total_messages": total or 0,
        "sent": status_counts["sent"],
        "delivered": status_counts["delivered"],
        "read": status_counts["read"],
        "failed": status_counts["failed"],
        "pending": pending or 0,
        "opted_in_candidates": opted_in or 0,
    }


@router.get("/admin/whatsapp/configuration")
async def whatsapp_configuration(
    current_user: User = Depends(require_admin),
):
    return {
        "enabled": settings.WHATSAPP_ENABLED,
        "send_ready": bool(
            settings.WHATSAPP_ENABLED
            and settings.META_ACCESS_TOKEN
            and settings.META_PHONE_NUMBER_ID
        ),
        "webhook_ready": bool(
            settings.META_WEBHOOK_VERIFY_TOKEN
            and (settings.META_WEBHOOK_APP_SECRET or settings.META_APP_SECRET)
        ),
        "phone_number_id_configured": bool(settings.META_PHONE_NUMBER_ID),
        "waba_id_configured": bool(settings.META_WABA_ID),
        "access_token_configured": bool(settings.META_ACCESS_TOKEN),
        "app_secret_configured": bool(settings.META_APP_SECRET or settings.META_WEBHOOK_APP_SECRET),
        "webhook_verify_token_configured": bool(settings.META_WEBHOOK_VERIFY_TOKEN),
        "graph_api_version": settings.META_GRAPH_API_VERSION,
        "application_template": settings.WHATSAPP_APPLICATION_TEMPLATE,
        "status_template": settings.WHATSAPP_STATUS_TEMPLATE,
        "template_language": settings.WHATSAPP_TEMPLATE_LANGUAGE,
    }


@router.get("/admin/whatsapp/messages")
async def whatsapp_admin_messages(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
):
    stmt = select(WhatsAppMessage).order_by(desc(WhatsAppMessage.created_at)).limit(limit)
    if status_filter:
        stmt = stmt.where(WhatsAppMessage.delivery_status == status_filter)
    result = await db.execute(stmt)
    messages = result.scalars().all()
    output = []
    for item in messages:
        phone = item.recipient_phone
        masked = phone[:5] + "*" * max(0, len(phone) - 8) + phone[-3:] if len(phone) > 8 else "***"
        output.append({
            "id": item.id,
            "candidate_user_id": item.user_id,
            "phone_number": masked,
            "application_id": item.application_id,
            "message_type": item.message_type,
            "template_name": item.template_name,
            "delivery_status": item.delivery_status,
            "sent_at": item.sent_at,
            "created_at": item.created_at,
            "error_code": item.error_code if current_user.role == "SUPER_ADMIN" else None,
            "error_message": item.error_message if current_user.role == "SUPER_ADMIN" else None,
        })
    return output
