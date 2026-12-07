import hashlib
import hmac

import pytest
from fastapi import FastAPI, HTTPException, Request, Response
from httpx import ASGITransport, AsyncClient

from app.api.auth import register_candidate
from app.api.whatsapp_webhooks import router, webhook_event_identifier
from app.core.config import settings
from app.schemas.auth import CandidateRegisterRequest
from app.services.whatsapp_service import verify_meta_signature


@pytest.mark.asyncio
async def test_webhook_verification_returns_plain_text_challenge(monkeypatch):
    monkeypatch.setattr(settings, "META_WEBHOOK_VERIFY_TOKEN", "local-test-token")
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/v1/whatsapp/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "local-test-token",
                "hub.challenge": "challenge-123",
            },
        )

    assert response.status_code == 200
    assert response.text == "challenge-123"
    assert response.headers["content-type"].startswith("text/plain")


def test_webhook_event_identifier_is_stable_and_distinguishes_events():
    first = b'{"entry":[{"id":"same-waba","changes":[{"value":{"statuses":[{"id":"one","status":"sent"}]}}]}]}'
    second = b'{"entry":[{"id":"same-waba","changes":[{"value":{"statuses":[{"id":"two","status":"delivered"}]}}]}]}'

    assert webhook_event_identifier(first) == hashlib.sha256(first).hexdigest()
    assert webhook_event_identifier(first) != webhook_event_identifier(second)


def test_meta_signature_verification_uses_app_secret(monkeypatch):
    body = b'{"entry":[]}'
    secret = "local-test-secret"
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    monkeypatch.setattr(settings, "META_WEBHOOK_APP_SECRET", secret)
    monkeypatch.setattr(settings, "META_APP_SECRET", "")

    assert verify_meta_signature(body, f"sha256={signature}")
    assert not verify_meta_signature(body, "sha256=invalid")


@pytest.mark.asyncio
async def test_candidate_cannot_claim_whatsapp_consent_without_valid_phone():
    payload = CandidateRegisterRequest(
        full_name="Test Candidate",
        email="candidate@example.com",
        phone=None,
        whatsapp_consent=True,
        password="test-password",
        confirm_password="test-password",
        terms_accepted=True,
    )
    request = Request({
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/auth/register/candidate",
        "raw_path": b"/api/v1/auth/register/candidate",
        "query_string": b"",
        "headers": [],
        "client": ("test", 1234),
        "server": ("test", 80),
    })

    with pytest.raises(HTTPException) as error:
        await register_candidate(payload, Response(), request, db=None)

    assert error.value.status_code == 400
    assert "valid international phone number" in error.value.detail
