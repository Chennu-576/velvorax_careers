import hashlib
import hmac

import pytest

from app.core.config import settings
from app.services.razorpay_service import RazorpayService


def test_checkout_signature_is_verified_with_server_secret(monkeypatch):
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "test_key_secret")
    message = "order_test_123|pay_test_456"
    signature = hmac.new(
        b"test_key_secret", message.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    assert RazorpayService.verify_checkout_signature(
        "order_test_123", "pay_test_456", signature
    )
    assert not RazorpayService.verify_checkout_signature(
        "order_test_123", "pay_other", signature
    )
    assert not RazorpayService.verify_checkout_signature(
        "order_test_123", "pay_test_456", "invalid"
    )


def test_checkout_signature_fails_closed_without_secret(monkeypatch):
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "")
    assert not RazorpayService.verify_checkout_signature("order", "payment", "signature")


def test_webhook_signature_uses_raw_body_and_webhook_secret(monkeypatch):
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "webhook_test_secret")
    body = b'{"event":"payment.captured","payload":{}}'
    signature = hmac.new(b"webhook_test_secret", body, hashlib.sha256).hexdigest()

    assert RazorpayService.verify_webhook_signature(body, signature)
    assert not RazorpayService.verify_webhook_signature(body + b" ", signature)
    assert not RazorpayService.verify_webhook_signature(body, "invalid")


@pytest.mark.asyncio
async def test_order_creation_uses_caller_server_amount_and_inr(monkeypatch):
    captured = {}

    async def fake_request(method, path, *, payload=None):
        captured.update(method=method, path=path, payload=payload)
        return {"id": "order_test_123", **payload}

    monkeypatch.setattr(RazorpayService, "_request", fake_request)
    result = await RazorpayService.create_order(
        amount_paise=1000,
        receipt="vxc_test_receipt",
        purpose="CANDIDATE_CREDITS",
        user_id=42,
    )

    assert result["amount"] == 1000
    assert captured["method"] == "POST"
    assert captured["path"] == "/orders"
    assert captured["payload"]["amount"] == 1000
    assert captured["payload"]["currency"] == "INR"
    assert captured["payload"]["notes"] == {
        "purpose": "CANDIDATE_CREDITS",
        "user_id": "42",
    }
