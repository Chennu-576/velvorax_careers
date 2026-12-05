import hashlib
import hmac
import logging
from typing import Any, Dict

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)
RAZORPAY_API_BASE = "https://api.razorpay.com/v1"


class RazorpayService:
    @staticmethod
    def configured() -> bool:
        return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)

    @staticmethod
    def verify_checkout_signature(order_id: str, payment_id: str, signature: str) -> bool:
        if not settings.RAZORPAY_KEY_SECRET:
            return False
        digest = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            f"{order_id}|{payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(digest, signature)

    @staticmethod
    def verify_webhook_signature(body: bytes, signature: str) -> bool:
        if not settings.RAZORPAY_WEBHOOK_SECRET:
            return False
        digest = hmac.new(
            settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(digest, signature)

    @staticmethod
    async def _request(method: str, path: str, *, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        if not RazorpayService.configured():
            raise RuntimeError("Razorpay is not configured")
        try:
            async with httpx.AsyncClient(
                base_url=RAZORPAY_API_BASE,
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                timeout=20.0,
            ) as client:
                response = await client.request(method, path, json=payload)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("Razorpay API request failed (%s).", type(error).__name__)
            raise RuntimeError("Razorpay request could not be completed") from error

    @staticmethod
    async def create_order(
        *, amount_paise: int, receipt: str, purpose: str, user_id: int, job_id: int | None = None
    ) -> Dict[str, Any]:
        notes = {"purpose": purpose, "user_id": str(user_id)}
        if job_id is not None:
            notes["job_id"] = str(job_id)
        return await RazorpayService._request(
            "POST",
            "/orders",
            payload={"amount": amount_paise, "currency": "INR", "receipt": receipt, "notes": notes},
        )

    @staticmethod
    async def fetch_payment(payment_id: str) -> Dict[str, Any]:
        return await RazorpayService._request("GET", f"/payments/{payment_id}")

    @staticmethod
    async def fetch_order_payments(order_id: str) -> Dict[str, Any]:
        return await RazorpayService._request("GET", f"/orders/{order_id}/payments")
