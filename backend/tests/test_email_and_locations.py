import pytest
from app.core.config import settings
from app.services.email_service import EmailService
from app.schemas.auth import CandidateRegisterRequest
from app.api.locations import (
    CountryResponse,
    StateResponse,
    DistrictResponse,
    CityResponse,
    MandalResponse,
    PostalCodeResponse,
)

def test_email_configuration_enforces_gmail_smtp():
    assert settings.EMAIL_PROVIDER == "smtp"
    assert "gmail.com" in settings.SMTP_HOST
    assert settings.SMTP_PORT == 587
    assert settings.SMTP_USE_TLS is True
    # Ensure Resend is no longer a delivery provider attribute
    assert not hasattr(settings, "RESEND_API_KEY") or not getattr(settings, "RESEND_API_KEY", None)

def test_email_service_dispatch_routes_to_smtp():
    # EmailService should not have _send_resend method
    assert not hasattr(EmailService, "_send_resend")
    assert hasattr(EmailService, "_send_smtp")
    assert hasattr(EmailService, "send_verification_email")
    assert hasattr(EmailService, "send_password_reset_email")

@pytest.mark.asyncio
async def test_application_confirmation_email_uses_dynamic_values_and_escapes_html(monkeypatch):
    captured = {}

    async def capture_email(to_email, subject, body, html_body=None):
        captured.update(to_email=to_email, subject=subject, body=body, html_body=html_body)
        return True

    monkeypatch.setattr(EmailService, "_send_email", staticmethod(capture_email))

    sent = await EmailService.send_application_confirmation_email(
        candidate_email="candidate@example.com",
        candidate_name="Taylor <Candidate>",
        job_title="Engineer & Analyst",
        company_name="Example <Company>",
    )

    assert sent is True
    assert captured["to_email"] == "candidate@example.com"
    assert captured["subject"] == "Application Received: Engineer & Analyst at Example <Company>"
    assert "Dear Taylor <Candidate>" in captured["body"]
    assert "Engineer &amp; Analyst" in captured["html_body"]
    assert "Example &lt;Company&gt;" in captured["html_body"]
    assert "name=\"viewport\"" in captured["html_body"]

def test_candidate_registration_schema_with_locations():
    req = CandidateRegisterRequest(
        full_name="Candidate Tester",
        email="candidate.test@example.com",
        password="SecurePassword123!",
        confirm_password="SecurePassword123!",
        country_id=1,
        state_id=1,
        district_id=1,
        city_id=1,
        mandal_id=1,
        postal_code_id=1,
        country="India",
        state="Telangana",
        city="Hyderabad",
        pin_code="500081",
        terms_accepted=True,
    )
    assert req.country_id == 1
    assert req.state_id == 1
    assert req.district_id == 1
    assert req.city_id == 1
    assert req.mandal_id == 1
    assert req.postal_code_id == 1
    assert req.country == "India"
    assert req.pin_code == "500081"

def test_location_response_models():
    country = CountryResponse(
        id=1,
        name="India",
        iso2="IN",
        iso3="IND",
        phone_code="+91",
        region="Asia",
        currency_code="INR",
        flag_emoji="🇮🇳",
        is_active=True,
        active_jobs_count=5,
    )
    assert country.id == 1
    assert country.name == "India"

    state = StateResponse(
        id=1,
        country_id=1,
        name="Telangana",
        code="TG",
        is_active=True,
    )
    assert state.id == 1
    assert state.name == "Telangana"

    district = DistrictResponse(
        id=1,
        state_id=1,
        name="Hyderabad",
        is_active=True,
    )
    assert district.id == 1
    assert district.name == "Hyderabad"

    city = CityResponse(
        id=1,
        state_id=1,
        district_id=1,
        name="Hyderabad",
        is_active=True,
    )
    assert city.id == 1
    assert city.district_id == 1

    mandal = MandalResponse(
        id=1,
        district_id=1,
        name="Shaikpet",
        is_active=True,
    )
    assert mandal.id == 1
    assert mandal.district_id == 1

    postal = PostalCodeResponse(
        id=1,
        city_id=1,
        district_id=1,
        mandal_id=1,
        pin_code="500081",
        locality_name="Madhapur",
    )
    assert postal.pin_code == "500081"
    assert postal.locality_name == "Madhapur"
