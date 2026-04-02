import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.files.validators import MAX_ONBOARDING_PDF_BYTES, validate_onboarding_pdf


def test_validate_onboarding_pdf_accepts_minimal_pdf():
    f = SimpleUploadedFile("x.pdf", b"%PDF-1.0\n%\xe2\xe3\xcf\xd3\n", content_type="application/pdf")
    validate_onboarding_pdf(f)


def test_validate_onboarding_pdf_rejects_empty():
    with pytest.raises(ValidationError):
        validate_onboarding_pdf(None)


def test_validate_onboarding_pdf_rejects_oversized():
    body = b"%PDF-1.0\n" + b"x" * (MAX_ONBOARDING_PDF_BYTES + 1)
    f = SimpleUploadedFile("big.pdf", body, content_type="application/pdf")
    with pytest.raises(ValidationError, match="1MB"):
        validate_onboarding_pdf(f)


def test_validate_onboarding_pdf_rejects_non_pdf_extension():
    f = SimpleUploadedFile("x.txt", b"%PDF-1.0\n", content_type="application/pdf")
    with pytest.raises(ValidationError, match="pdf"):
        validate_onboarding_pdf(f)


def test_validate_onboarding_pdf_rejects_bad_magic():
    f = SimpleUploadedFile("x.pdf", b"NOTPDF\n", content_type="application/pdf")
    with pytest.raises(ValidationError, match="PDF"):
        validate_onboarding_pdf(f)


def test_validate_onboarding_pdf_octet_stream_allowed():
    f = SimpleUploadedFile("x.pdf", b"%PDF-1.0\n", content_type="application/octet-stream")
    validate_onboarding_pdf(f)


def test_validate_onboarding_pdf_rejects_disallowed_content_type():
    f = SimpleUploadedFile("x.pdf", b"%PDF-1.0\n", content_type="image/png")
    with pytest.raises(ValidationError, match="PDF"):
        validate_onboarding_pdf(f)
