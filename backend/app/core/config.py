from pathlib import Path
from typing import List, Literal, Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "VELVORAX Careers API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str
    # Security & Verification
    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    SUPERADMIN_EMAIL: str
    SUPERADMIN_PASSWORD: Optional[str] = None
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "https://velvorsax-careers.vercel.app"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    # Email delivery via Gmail SMTP
    EMAIL_PROVIDER: str = "smtp"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    EMAIL_FROM: str = Field(
        default="",
        validation_alias=AliasChoices("EMAIL_FROM", "SMTP_FROM_EMAIL"),
    )

    # Supabase Infrastructure
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("SUPABASE_ANON_KEY", "SUPABASE_PUBLISHABLE_KEY")
    )
    SUPABASE_SERVICE_ROLE_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_SECRET_KEY")
    )
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_JWT_JWKS_URL: str = ""
    SUPABASE_STORAGE_BUCKET: str = Field(
        default="resumes",
        validation_alias=AliasChoices("SUPABASE_STORAGE_BUCKET", "SUPABASE_RESUME_BUCKET")
    )

    # Resume Storage & Optimization Constraints
    BLOB_READ_WRITE_TOKEN: str = ""
    MAX_RESUME_SIZE_BYTES: int = 1 * 1024 * 1024  # 1 MB strict ceiling (1,048,576 bytes)
    PREFERRED_RESUME_MAX_BYTES: int = 400 * 1024  # 300-400 KB preferred optimization threshold
    MAX_TOTAL_STORAGE_BYTES: int = 950 * 1024 * 1024  # 950 MB safety threshold

    # Razorpay credentials are server-side only. The Key ID may be returned to
    # authenticated clients to initialize Checkout; secret values must not be.
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""

    # Meta WhatsApp Cloud API (server-side only)
    WHATSAPP_ENABLED: bool = False
    META_APP_ID: str = Field(
        default="",
        validation_alias=AliasChoices("META_APP_ID", "WHATSAPP_APP_ID"),
    )
    META_APP_SECRET: str = Field(
        default="",
        validation_alias=AliasChoices("META_APP_SECRET", "WHATSAPP_APP_SECRET"),
    )
    META_GRAPH_API_VERSION: str = Field(
        default="v21.0",
        validation_alias=AliasChoices("META_GRAPH_API_VERSION", "WHATSAPP_API_VERSION"),
    )
    META_PHONE_NUMBER_ID: str = Field(
        default="",
        validation_alias=AliasChoices("META_PHONE_NUMBER_ID", "WHATSAPP_PHONE_NUMBER_ID"),
    )
    META_WABA_ID: str = Field(
        default="",
        validation_alias=AliasChoices("META_WABA_ID", "WHATSAPP_BUSINESS_ACCOUNT_ID"),
    )
    META_ACCESS_TOKEN: str = Field(
        default="",
        validation_alias=AliasChoices("META_ACCESS_TOKEN", "WHATSAPP_ACCESS_TOKEN"),
    )
    META_WEBHOOK_VERIFY_TOKEN: str = Field(
        default="",
        validation_alias=AliasChoices("META_WEBHOOK_VERIFY_TOKEN", "WHATSAPP_VERIFY_TOKEN"),
    )
    META_WEBHOOK_APP_SECRET: str = Field(
        default="",
        validation_alias=AliasChoices(
            "META_WEBHOOK_APP_SECRET",
            "WHATSAPP_WEBHOOK_APP_SECRET",
        ),
    )
    WHATSAPP_APPLICATION_TEMPLATE: str = "application_confirmation"
    WHATSAPP_STATUS_TEMPLATE: str = "application_status_update"
    WHATSAPP_TEMPLATE_LANGUAGE: str = "en"
    WHATSAPP_API_TIMEOUT: int = 15

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "https://velvorax-careers.vercel.app",
    ]

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()



