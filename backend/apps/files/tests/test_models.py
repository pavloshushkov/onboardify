import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.files.models import StoredFile


@pytest.mark.django_db
def test_stored_file_str():
    f = SimpleUploadedFile("doc.pdf", b"%PDF-1.0\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=f)
    assert "StoredFile" in str(doc)
    assert str(doc.pk) in str(doc)


@pytest.mark.django_db
def test_stored_file_upload_to_unique_path():
    f1 = SimpleUploadedFile("../../etc/passwd.pdf", b"%PDF-1.0\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=f1)
    assert "onboarding_pdf/" in doc.file.name
    assert "passwd.pdf" in doc.file.name or "passwd" in doc.file.name
