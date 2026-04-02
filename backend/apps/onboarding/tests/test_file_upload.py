import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.onboarding.models import OnboardAnswer, OnboardQuestion, OnboardVersion
from apps.users.models import User

MINIMAL_PDF = b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.mark.django_db
def test_post_multipart_file_answer_persists():
    ver = OnboardVersion.objects.create(version="test-v-upload", is_active=True)
    q_file = OnboardQuestion.objects.create(
        version=ver,
        question_text="Passport PDF",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=4,
    )
    user = User.objects.create_user(
        email="upload@example.com",
        password="pass12345",
        first_name="U",
        last_name="P",
        date_of_birth="1991-02-03",
    )
    user.status = User.Status.REGISTERED
    user.save(update_fields=["status"])

    client = APIClient()
    client.force_authenticate(user=user)

    pdf = SimpleUploadedFile("doc.pdf", MINIMAL_PDF, content_type="application/pdf")
    url = reverse("onboarding-answers")
    res = client.post(
        url,
        {"question_id": str(q_file.pk), "file": pdf},
        format="multipart",
    )
    assert res.status_code == 200, res.data

    ans = OnboardAnswer.objects.get(
        user_onboarding__user=user,
        question=q_file,
    )
    assert ans.document_id is not None
    assert ans.document.file.name.endswith(".pdf")


@pytest.mark.django_db
def test_post_multipart_yes_no_answer():
    ver = OnboardVersion.objects.create(version="test-v-yn", is_active=True)
    q = OnboardQuestion.objects.create(
        version=ver,
        question_text="OK?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    user = User.objects.create_user(
        email="yn@example.com",
        password="pass12345",
        first_name="Y",
        last_name="N",
        date_of_birth="1992-03-04",
    )
    user.status = User.Status.REGISTERED
    user.save(update_fields=["status"])

    client = APIClient()
    client.force_authenticate(user=user)
    url = reverse("onboarding-answers")
    res = client.post(
        url,
        {"question_id": str(q.pk), "answer_boolean": "true"},
        format="multipart",
    )
    assert res.status_code == 200, res.data
    ans = OnboardAnswer.objects.get(user_onboarding__user=user, question=q)
    assert ans.answer_boolean is True
