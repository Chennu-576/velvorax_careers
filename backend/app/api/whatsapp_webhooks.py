import hashlib
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Query, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.models.whatsapp import WhatsAppConsent, WhatsAppMessage, WhatsAppWebhookEvent
from app.services.whatsapp_service import verify_meta_signature

router = APIRouter(tags=["WhatsApp Webhooks"])


def webhook_event_identifier(raw_body: bytes) -> str:
    return hashlib.sha256(raw_body).hexdigest()


@router.get("/whatsapp/webhook")
async def verify_webhook(
    hub_mode: Optional[str] = Query(default=None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(default=None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(default=None, alias="hub.challenge"),
):
    if (
        hub_mode == "subscribe"
        and hub_verify_token
        and hub_challenge is not None
        and settings.META_WEBHOOK_VERIFY_TOKEN
        and hub_verify_token == settings.META_WEBHOOK_VERIFY_TOKEN
    ):
        return PlainTextResponse(content=hub_challenge)
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Webhook verification failed.")


@router.post("/whatsapp/webhook")
async def receive_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not verify_meta_signature(raw_body, signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    payload = await request.json()
    event = WhatsAppWebhookEvent(
        event_identifier=webhook_event_identifier(raw_body),
        event_type="meta.webhook",
        payload=payload,
        processing_status="received",
    )
    db.add(event)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return {"status": "duplicate"}

    await db.refresh(event)
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for status_item in value.get("statuses", []):
                    meta_id = status_item.get("id")
                    if not meta_id:
                        continue
                    result = await db.execute(
                        select(WhatsAppMessage).where(WhatsAppMessage.meta_message_id == str(meta_id))
                    )
                    message = result.scalar_one_or_none()
                    if message is None:
                        continue
                    status_name = status_item.get("status")
                    now = datetime.now(timezone.utc)
                    if status_name in ("sent", "delivered", "read", "failed"):
                        message.delivery_status = status_name
                        if status_name == "sent":
                            message.sent_at = now
                        elif status_name == "delivered":
                            message.delivered_at = now
                        elif status_name == "read":
                            message.read_at = now
                        elif status_name == "failed":
                            message.failed_at = now
                            errors = status_item.get("errors") or []
                            if errors:
                                message.error_code = str(errors[0].get("code") or "")
                                message.error_message = errors[0].get("title") or errors[0].get("message")
                for incoming in value.get("messages", []):
                    text = ((incoming.get("text") or {}).get("body") or "").strip().upper()
                    if text in ("STOP", "STOP ALL", "UNSUBSCRIBE", "CANCEL"):
                        phone = incoming.get("from")
                        if phone:
                            result = await db.execute(
                                select(WhatsAppConsent).where(
                                    WhatsAppConsent.phone_number.in_([phone, "+" + phone])
                                )
                            )
                            for consent in result.scalars().all():
                                consent.is_opted_in = False
                                consent.consent_revoked_at = datetime.now(timezone.utc)
        event.processing_status = "processed"
        event.processed_at = datetime.now(timezone.utc)
        await db.commit()
    except Exception as error:
        await db.rollback()
        event.processing_status = "failed"
        event.error_message = type(error).__name__
        await db.commit()
    return {"status": "processed"}
