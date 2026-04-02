import uuid
from pathlib import Path

from django.db import models

def stored_file_upload_to(_instance, filename: str) -> str:
    safe = Path(filename).name
    return f"onboarding_pdf/{uuid.uuid4().hex}/{safe}"


def stored_pdf_upload_to(_instance, filename: str) -> str:
    # Backward-compatible alias for historical migrations.
    return stored_file_upload_to(_instance, filename)


class StoredFile(models.Model):
    """Stored onboarding file; physical storage is managed by apps.files."""

    file = models.FileField(upload_to=stored_file_upload_to, max_length=512)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"StoredFile({self.pk})"
