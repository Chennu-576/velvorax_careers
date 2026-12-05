from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class RazorpayOrderResponse(BaseModel):
    key_id: str
    order_id: str
    amount: int
    currency: str = "INR"
    purpose: str
    credits: int = 0


class RazorpayPaymentVerification(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class CandidateCreditSummary(BaseModel):
    available_credits: int
    total_purchased: int
    total_used: int


class CommercePaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    purpose: str
    razorpay_order_id: str
    razorpay_payment_id: Optional[str] = None
    amount_paise: int
    currency: str
    status: str
    fulfillment_status: str
    credits: int
    payment_method: Optional[str] = None
    failure_code: Optional[str] = None
    failure_description: Optional[str] = None
    job_id: Optional[int] = None
    created_at: datetime
    verified_at: Optional[datetime] = None


class AdminCommercePaymentResponse(CommercePaymentResponse):
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    job_title: Optional[str] = None

