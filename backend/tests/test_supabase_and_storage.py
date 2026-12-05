import os
import sys
import io
import pytest
from fastapi import HTTPException

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.core.security import decode_token, create_access_token
from app.services.storage_service import (
    validate_magic_and_structure,
    scan_malware,
    PDF_MAGIC_BYTES,
    DOCX_MAGIC_BYTES,
)


def test_resume_size_configuration():
    """Verify strict 1 MB maximum resume size ceiling."""
    assert settings.MAX_RESUME_SIZE_BYTES == 1 * 1024 * 1024  # Exactly 1,048,576 bytes
    assert settings.PREFERRED_RESUME_MAX_BYTES == 400 * 1024  # 400 KB target threshold


def test_pdf_magic_bytes_validation():
    """Verify magic byte validation accepts valid PDFs and rejects invalid ones."""
    valid_pdf_header = PDF_MAGIC_BYTES + b"1.4\n%test\n"
    # Create minimal valid PDF
    import pypdf
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=100, height=100)
    pdf_bytes_io = io.BytesIO()
    writer.write(pdf_bytes_io)
    valid_pdf_content = pdf_bytes_io.getvalue()

    mime = validate_magic_and_structure(valid_pdf_content, "candidate_cv.pdf")
    assert mime == "application/pdf"

    # Corrupted header
    with pytest.raises(HTTPException) as exc_info:
        validate_magic_and_structure(b"NOT_A_PDF_CONTENT", "corrupted.pdf")
    assert exc_info.value.status_code == 400


def test_docx_validation():
    """Verify DOCX validation with docx magic bytes and structure."""
    import docx
    doc = docx.Document()
    doc.add_paragraph("Test Resume Content")
    docx_bytes_io = io.BytesIO()
    doc.save(docx_bytes_io)
    valid_docx_content = docx_bytes_io.getvalue()

    mime = validate_magic_and_structure(valid_docx_content, "resume.docx")
    assert "officedocument.wordprocessingml" in mime

    # Corrupted DOCX
    with pytest.raises(HTTPException) as exc_info:
        validate_magic_and_structure(b"INVALID_DOCX_HEADER", "corrupted.docx")
    assert exc_info.value.status_code == 400


def test_unsupported_extensions_rejected():
    """Verify arbitrary or executable extensions are immediately rejected."""
    with pytest.raises(HTTPException) as exc_info:
        validate_magic_and_structure(b"some content", "malicious.exe")
    assert exc_info.value.status_code == 400
    assert "Unsupported file extension" in exc_info.value.detail


def test_malware_scanner_hook():
    """Verify malware scan hook detects script tags or shell binaries."""
    clean_bytes = b"Professional Summary: Senior Full Stack Engineer"
    assert scan_malware(clean_bytes) is True

    suspicious_bytes = b"<script>alert('xss')</script>"
    assert scan_malware(suspicious_bytes) is False

    powershell_bytes = b"powershell -ExecutionPolicy Bypass"
    assert scan_malware(powershell_bytes) is False


def test_jwt_token_encode_decode():
    """Verify JWT access token creation and decoding."""
    token = create_access_token(
        subject="test@velvorax.tech",
        role="CANDIDATE",
        user_id=42,
    )
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "test@velvorax.tech"
    assert payload["user_id"] == 42
    assert payload["role"] == "CANDIDATE"
