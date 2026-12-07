import hmac
import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Optional

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models.whatsapp import WhatsAppConsent, WhatsAppMessage, WhatsAppNotificationSettings


logger = logging.getLogger(__name__)
E164_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_e164(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if phone and phone.strip().startswith("+"):
        normalized = "+" + digits
    elif digits:
        normalized = "+" + digits
    else:
        return ""
    return normalized if E164_PATTERN.fullmatch(normalized) else ""


def verify_meta_signature(raw_body: bytes, signature_header: Optional[str]) -> bool:
    secret = settings.META_WEBHOOK_APP_SECRET or settings.META_APP_SECRET
    if not secret or not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    supplied = signature_header.split("=", 1)[1]
    return hmac.compare_digest(expected, supplied)


async def get_candidate_consent(db: AsyncSession, user_id: int) -> Optional[WhatsAppConsent]:
    result = await db.execute(select(WhatsAppConsent).where(WhatsAppConsent.user_id == user_id))
    return result.scalar_one_or_none()


async def get_or_create_settings(db: AsyncSession, user_id: int) -> WhatsAppNotificationSettings:
    result = await db.execute(
        select(WhatsAppNotificationSettings).where(
            WhatsAppNotificationSettings.user_id == user_id
        )
    )
    item = result.scalar_one_or_none()
    if item is None:
        item = WhatsAppNotificationSettings(user_id=user_id)
        db.add(item)
        await db.flush()
    return item


async def enqueue_application_notification(
    db: AsyncSession,
    user_id: int,
    application_id: int,
    candidate_name: str,
    job_title: str,
    company_name: str,
    event_type: str = "APPLICATION_CONFIRMATION",
    status_value: Optional[str] = None,
) -> bool:
    consent = await get_candidate_consent(db, user_id)
    if consent is None or not consent.is_opted_in or consent.consent_revoked_at is not None:
        return False

    phone = normalize_e164(consent.phone_number)
    if not phone:
        return False

    notification_settings = await get_or_create_settings(db, user_id)
    if event_type == "APPLICATION_CONFIRMATION":
        if not notification_settings.application_confirmation_enabled:
            return False
        template_name = settings.WHATSAPP_APPLICATION_TEMPLATE
    else:
        if not notification_settings.application_status_updates_enabled:
            return False
        template_name = settings.WHATSAPP_STATUS_TEMPLATE

    if not settings.WHATSAPP_ENABLED:
        return False

    payload = {
        "candidate_name": candidate_name,
        "job_title": job_title,
        "company_name": company_name,
        "template_name": template_name,
        "template_language": settings.WHATSAPP_TEMPLATE_LANGUAGE,
    }
    if status_value:
        payload["status"] = status_value
    idempotency_key = (
        f"{event_type.lower()}:{application_id}:{status_value.lower()}"
        if status_value
        else f"{event_type.lower()}:{application_id}"
    )
    from app.models.whatsapp import WhatsAppOutbox

    existing = await db.execute(
        select(WhatsAppOutbox).where(
            WhatsAppOutbox.idempotency_key == idempotency_key
        )
    )
    if existing.scalar_one_or_none() is not None:
        return False

    db.add(WhatsAppOutbox(
        user_id=user_id,
        application_id=application_id,
        event_type=event_type,
        recipient_phone=phone,
        payload=payload,
        idempotency_key=idempotency_key,
        status="queued",
    ))
    return True


async def send_template_message(
    recipient_phone: str,
    template_name: str,
    language_code: str,
    components: list[dict],
) -> tuple[str, Optional[str]]:
    if not settings.WHATSAPP_ENABLED:
        return "", "WHATSAPP_DISABLED"
    if not settings.META_ACCESS_TOKEN or not settings.META_PHONE_NUMBER_ID:
        return "", "WHATSAPP_CREDENTIALS_MISSING"

    phone = normalize_e164(recipient_phone)
    if not phone:
        return "", "INVALID_PHONE_NUMBER"

    url = (
        f"https://graph.facebook.com/{settings.META_GRAPH_API_VERSION}/"
        f"{settings.META_PHONE_NUMBER_ID}/messages"
    )
    payload = {
        "messaging_product": "whatsapp",
        "to": phone.lstrip("+"),
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language_code},
            "components": components,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=settings.WHATSAPP_API_TIMEOUT) as client:
            response = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
    except httpx.TimeoutException:
        return "", "NETWORK_TIMEOUT"
    except httpx.HTTPError:
        return "", "META_API_UNAVAILABLE"

    if response.status_code >= 400:
        try:
            error = response.json().get("error", {})
            code = str(error.get("code") or response.status_code)
            message = error.get("message") or "Meta rejected the WhatsApp message."
        except Exception:
            code = str(response.status_code)
            message = "Meta rejected the WhatsApp message."
        logger.warning("WhatsApp provider request failed with code %s", code)
        return "", code + ":" + message

    try:
        data = response.json()
    except ValueError:
        logger.warning("WhatsApp provider returned a non-JSON success response.")
        return "", "META_INVALID_RESPONSE"
    message_id = ""
    messages = data.get("messages") if isinstance(data, dict) else None
    if messages:
        message_id = str(messages[0].get("id") or "")
    if not message_id:
        logger.warning("WhatsApp provider response did not contain a message identifier.")
        return "", "META_RESPONSE_MISSING_MESSAGE_ID"
    return message_id, None
