import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.core.config import settings
from app.models.whatsapp import WhatsAppConsent, WhatsAppMessage, WhatsAppOutbox
from app.services.whatsapp_service import send_template_message, normalize_e164


logger = logging.getLogger(__name__)


PERMANENT_ERROR_PREFIXES = (
    "INVALID_PHONE_NUMBER",
    "WHATSAPP_DISABLED",
    "WHATSAPP_CREDENTIALS_MISSING",
)


async def process_one(db: AsyncSession) -> bool:
    now = datetime.now(timezone.utc)
    stale_locked_before = now - timedelta(minutes=10)
    result = await db.execute(
        select(WhatsAppOutbox)
        .where(
            WhatsAppOutbox.status.in_(["queued", "retry"]),
            WhatsAppOutbox.next_attempt_at <= now,
            (
                (WhatsAppOutbox.locked_at.is_(None))
                | (WhatsAppOutbox.locked_at < stale_locked_before)
            ),
        )
        .order_by(WhatsAppOutbox.next_attempt_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    outbox = result.scalar_one_or_none()
    if outbox is None:
        return False

    outbox.status = "processing"
    outbox.locked_at = now
    outbox.attempts += 1
    await db.commit()

    consent_result = await db.execute(
        select(WhatsAppConsent).where(WhatsAppConsent.user_id == outbox.user_id)
    )
    consent = consent_result.scalar_one_or_none()
    phone = normalize_e164(outbox.recipient_phone)
    if consent is None or not consent.is_opted_in or consent.consent_revoked_at is not None or not phone:
        outbox.status = "cancelled"
        outbox.last_error = "Consent absent or revoked"
        outbox.locked_at = None
        await db.commit()
        return True

    payload = outbox.payload or {}
    template_name = str(payload.get("template_name") or settings.WHATSAPP_APPLICATION_TEMPLATE)
    language = str(payload.get("template_language") or settings.WHATSAPP_TEMPLATE_LANGUAGE)
    candidate_name = str(payload.get("candidate_name") or "Applicant")
    job_title = str(payload.get("job_title") or "")
    company_name = str(payload.get("company_name") or "")
    status_value = str(payload.get("status") or "")

    components = [
        {
            "type": "body",
            "parameters": [
                {"type": "text", "text": candidate_name},
                {"type": "text", "text": job_title},
                {"type": "text", "text": company_name},
            ],
        }
    ]
    if status_value:
        components = [
            {
                "type": "body",
                "parameters": [
                    {"type": "text", "text": candidate_name},
                    {"type": "text", "text": job_title},
                    {"type": "text", "text": status_value},
                ],
            }
        ]

    message_id, error = await send_template_message(
        recipient_phone=phone,
        template_name=template_name,
        language_code=language,
        components=components,
    )
    if error:
        permanent = any(error.startswith(prefix) for prefix in PERMANENT_ERROR_PREFIXES)
        if not permanent:
            try:
                error_code = int(error.split(":", 1)[0])
                permanent = 400 <= error_code < 500 and error_code not in (429,)
            except ValueError:
                permanent = False

        if permanent or outbox.attempts >= outbox.max_attempts:
            outbox.status = "failed"
        else:
            outbox.status = "retry"
            backoff_seconds = min(900, 30 * (2 ** max(outbox.attempts - 1, 0)))
            outbox.next_attempt_at = datetime.now(timezone.utc) + timedelta(seconds=backoff_seconds)
        outbox.last_error = error[:1000]
        outbox.locked_at = None
        await db.commit()
        return True

    message = WhatsAppMessage(
        user_id=outbox.user_id,
        application_id=outbox.application_id,
        recipient_phone=phone,
        message_type=outbox.event_type.lower(),
        template_name=template_name,
        template_language=language,
        message_content_snapshot=f"{candidate_name} | {job_title} | {company_name}",
        meta_message_id=message_id or None,
        delivery_status="sent" if message_id else "queued",
        sent_at=datetime.now(timezone.utc) if message_id else None,
    )
    db.add(message)
    outbox.status = "completed"
    outbox.locked_at = None
    outbox.last_error = None
    await db.commit()
    return True


async def run_forever(poll_interval_seconds: float = 5.0) -> None:
    while True:
        try:
            async with async_session_maker() as db:
                await process_one(db)
        except Exception:
            logger.exception("WhatsApp worker cycle failed")
        await asyncio.sleep(poll_interval_seconds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_forever())
