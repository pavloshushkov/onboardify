from django.core.exceptions import ValidationError

MAX_ONBOARDING_PDF_BYTES = 1 * 1024 * 1024
ALLOWED_PDF_CONTENT_TYPES = (
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
)


def validate_onboarding_pdf(upload) -> None:
    if not upload:
        raise ValidationError("File is required.")
    if upload.size > MAX_ONBOARDING_PDF_BYTES:
        raise ValidationError("PDF must be at most 1MB.")
    name = getattr(upload, "name", "") or ""
    if not name.lower().endswith(".pdf"):
        raise ValidationError("File must have .pdf extension.")

    upload.seek(0)
    header = upload.read(8)
    upload.seek(0)
    if not header.startswith(b"%PDF"):
        raise ValidationError("File content is not a PDF.")

    content_type = (getattr(upload, "content_type", None) or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_PDF_CONTENT_TYPES:
        raise ValidationError("Only PDF files are allowed.")
