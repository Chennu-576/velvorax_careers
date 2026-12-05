import secrets
import hashlib
from html import escape
import smtplib
import logging
import asyncio
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, EmailVerificationToken, PasswordResetToken
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    def generate_token() -> Tuple[str, str]:
        """
        Generates a secure random token and returns (raw_token, sha256_hash).
        The raw_token is sent to the user; the sha256_hash is stored in the database.
        """
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        return raw_token, token_hash

    @staticmethod
    async def create_verification_token(
        user_id: int,
        db: AsyncSession,
        hours_valid: int = 24,
        commit: bool = True,
    ) -> str:
        raw_token, token_hash = EmailService.generate_token()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=hours_valid)

        await db.execute(select(User.id).where(User.id == user_id).with_for_update())
        await db.execute(
            update(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.is_used.is_(False),
            )
            .values(is_used=True)
        )
        token_record = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            is_used=False
        )
        db.add(token_record)
        await db.flush()
        if commit:
            await db.commit()
        return raw_token

    @staticmethod
    async def verify_email_token(raw_token: str, db: AsyncSession) -> Optional[User]:
        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        stmt = (
            select(EmailVerificationToken)
            .where(
                EmailVerificationToken.token_hash == token_hash,
                EmailVerificationToken.is_used.is_(False),
            )
            .with_for_update()
        )
        result = await db.execute(stmt)
        token_record = result.scalar_one_or_none()

        if not token_record:
            return None

        # Check expiration
        now = datetime.now(timezone.utc)
        token_expiry = token_record.expires_at
        if token_expiry.tzinfo is None:
            token_expiry = token_expiry.replace(tzinfo=timezone.utc)

        if token_expiry <= now:
            return None

        user = (
            await db.execute(
                select(User)
                .where(User.id == token_record.user_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not user:
            return None

        await db.execute(
            update(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user.id,
                EmailVerificationToken.is_used.is_(False),
            )
            .values(is_used=True)
        )
        user.is_verified = True
        return user

    @staticmethod
    async def create_password_reset_token(
        user_id: int,
        db: AsyncSession,
        hours_valid: int = 2,
        commit: bool = True,
    ) -> str:
        raw_token, token_hash = EmailService.generate_token()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=hours_valid)

        await db.execute(select(User.id).where(User.id == user_id).with_for_update())
        await db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.is_used.is_(False),
            )
            .values(is_used=True)
        )
        token_record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            is_used=False
        )
        db.add(token_record)
        await db.flush()
        if commit:
            await db.commit()
        return raw_token

    @staticmethod
    async def verify_password_reset_token(raw_token: str, db: AsyncSession) -> Optional[User]:
        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        stmt = (
            select(PasswordResetToken)
            .where(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.is_used.is_(False),
            )
            .with_for_update()
        )
        result = await db.execute(stmt)
        token_record = result.scalar_one_or_none()

        if not token_record:
            return None

        # Check expiration
        now = datetime.now(timezone.utc)
        token_expiry = token_record.expires_at
        if token_expiry.tzinfo is None:
            token_expiry = token_expiry.replace(tzinfo=timezone.utc)

        if token_expiry <= now:
            return None

        user = (
            await db.execute(
                select(User)
                .where(User.id == token_record.user_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not user:
            return None

        token_record.is_used = True
        return user

    @staticmethod
    async def send_verification_email(email: str, raw_token: str, full_name: str = "User") -> bool:
        verification_link = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
        subject = "Verify your VELVORAX Careers email"
        body = (
            f"Hello {full_name},\n\n"
            "Please verify your VELVORAX Careers account by opening this link:\n"
            f"{verification_link}\n\n"
            "This link expires in 24 hours.\n"
        )
        return await EmailService._send_email(email, subject, body)

    @staticmethod
    async def send_password_reset_email(email: str, raw_token: str, full_name: str = "User") -> bool:
        reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
        subject = "Reset your VELVORAX Careers password"
        body = (
            f"Hello {full_name},\n\n"
            "Use this link to reset your password:\n"
            f"{reset_link}\n\n"
            "This link expires in 2 hours.\n"
        )
        return await EmailService._send_email(email, subject, body)

    @staticmethod
    async def send_job_status_notification(
        recruiter_email: str,
        job_title: str,
        status: str,
        reason: Optional[str] = None
    ) -> bool:
        subject = f"VELVORAX job status update: {job_title}"
        body = f"Your job '{job_title}' has status '{status}'."
        if reason:
            body += f"\n\nReason: {reason}"
        return await EmailService._send_email(recruiter_email, subject, body)

    @staticmethod
    async def send_application_confirmation_email(
        candidate_email: str,
        candidate_name: str,
        job_title: str,
        company_name: str,
    ) -> bool:
        candidate_name = candidate_name.strip() or "Applicant"
        subject = (
            f"Application Received: {job_title} at {company_name}"
            .replace("\r", " ")
            .replace("\n", " ")
        )
        body = (
            f"Dear {candidate_name},\n\n"
            f"Thank you for applying for the {job_title} position at {company_name}!\n\n"
            "We have successfully received your application, and it is currently under review by our HR team.\n\n"
            "If your profile matches our requirements, we will contact you regarding the next steps.\n\n"
            f"Thank you for your interest in joining {company_name}.\n\n"
            "Best regards,\n\n"
            f"HR Team\n{company_name}"
        )

        safe_candidate = escape(candidate_name, quote=True)
        safe_job = escape(job_title, quote=True)
        safe_company = escape(company_name, quote=True)
        html_body = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
      @media only screen and (max-width: 600px) {{
        .email-shell {{ width: 100% !important; }}
        .email-content {{ padding: 24px 20px !important; }}
      }}
    </style>
  </head>
  <body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif;color:#1f2937;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#f3f4f6;padding:24px 12px;">
      <tr><td align="center">
        <table role="presentation" class="email-shell" width="600" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;background:#ffffff;border-radius:12px;overflow:hidden;">
          <tr><td style="background:#111827;padding:20px 28px;color:#facc15;font-size:18px;font-weight:bold;">VELVORAX Careers</td></tr>
          <tr><td class="email-content" style="padding:32px 36px;font-size:15px;line-height:1.65;">
            <p style="margin:0 0 18px;">Dear {safe_candidate},</p>
            <p style="margin:0 0 18px;">Thank you for applying for the <strong>{safe_job}</strong> position at <strong>{safe_company}</strong>!</p>
            <p style="margin:0 0 18px;">We have successfully received your application, and it is currently under review by our HR team.</p>
            <p style="margin:0 0 18px;">If your profile matches our requirements, we will contact you regarding the next steps.</p>
            <p style="margin:0 0 24px;">Thank you for your interest in joining <strong>{safe_company}</strong>.</p>
            <p style="margin:0;">Best regards,<br><strong>HR Team</strong><br>{safe_company}</p>
          </td></tr>
        </table>
      </td></tr>
    </table>
  </body>
</html>"""
        return await EmailService._send_email(
            candidate_email,
            subject,
            body,
            html_body=html_body,
        )

    @staticmethod
    async def _send_email(
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        """
        Primary email dispatch method.
        Directly uses Gmail SMTP with App Password authentication.
        """
        if html_body is None:
            return await EmailService._send_smtp(to_email, subject, body)
        return await EmailService._send_smtp(to_email, subject, body, html_body=html_body)

    @staticmethod
    async def _send_smtp(
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        if not settings.SMTP_HOST:
            logger.warning("Email delivery failed: SMTP_HOST is not configured.")
            return False

        try:
            message = EmailMessage()
            message["Subject"] = subject
            message["From"] = settings.EMAIL_FROM
            message["To"] = to_email
            message.set_content(body)
            if html_body:
                message.add_alternative(html_body, subtype="html")

            def dispatch() -> None:
                if settings.SMTP_USE_SSL:
                    server = smtplib.SMTP_SSL(
                        settings.SMTP_HOST, settings.SMTP_PORT, timeout=30
                    )
                else:
                    server = smtplib.SMTP(
                        settings.SMTP_HOST, settings.SMTP_PORT, timeout=30
                    )

                with server:
                    if settings.SMTP_USE_TLS and not settings.SMTP_USE_SSL:
                        server.starttls()
                    if settings.SMTP_USERNAME:
                        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    server.send_message(message)

            await asyncio.to_thread(dispatch)
            logger.info("Email delivery succeeded via SMTP.")
            return True
        except (OSError, smtplib.SMTPException, ValueError) as error:
            logger.error(
                "Email delivery failed via SMTP (%s).",
                type(error).__name__,
            )
            return False
