from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.files.models import StoredFile
from apps.onboarding.models import OnboardAnswer, OnboardQuestion, OnboardVersion, UserOnboarding
from apps.users.models import User


@pytest.mark.django_db
def test_delete_onboard_answer_removes_stored_pdf():
    ver = OnboardVersion.objects.create(version="sig-v", is_active=True)
    q = OnboardQuestion.objects.create(
        version=ver,
        question_text="F",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=1,
    )
    user = User.objects.create_user(
        email="sig@example.com",
        password="x",
        first_name="S",
        last_name="G",
        date_of_birth="1990-01-01",
    )
    s = UserOnboarding.objects.create(
        user=user,
        version=ver,
        status=UserOnboarding.Status.IN_PROGRESS,
        expires_at=timezone.now() + timedelta(days=30),
        is_current=True,
    )
    pdf = SimpleUploadedFile("d.pdf", b"%PDF-1.0\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=pdf)
    ans = OnboardAnswer.objects.create(user_onboarding=s, question=q, document=doc)
    pk = doc.pk
    ans.delete()
    assert not StoredFile.objects.filter(pk=pk).exists()


@pytest.mark.django_db
def test_delete_answer_without_document_does_not_fail():
    ver = OnboardVersion.objects.create(version="sig-v2", is_active=True)
    q = OnboardQuestion.objects.create(
        version=ver,
        question_text="Y?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    user = User.objects.create_user(
        email="sig2@example.com",
        password="x",
        first_name="S",
        last_name="G",
        date_of_birth="1990-01-01",
    )
    s = UserOnboarding.objects.create(
        user=user,
        version=ver,
        status=UserOnboarding.Status.IN_PROGRESS,
        expires_at=timezone.now() + timedelta(days=30),
        is_current=True,
    )
    ans = OnboardAnswer.objects.create(user_onboarding=s, question=q, answer_boolean=True)
    ans.delete()


@pytest.mark.django_db
def test_delete_onboard_answer_keeps_shared_stored_pdf():
    ver = OnboardVersion.objects.create(version="sig-v3", is_active=True)
    q1 = OnboardQuestion.objects.create(
        version=ver,
        question_text="F1",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=1,
    )
    q2 = OnboardQuestion.objects.create(
        version=ver,
        question_text="F2",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=2,
    )
    user = User.objects.create_user(
        email="sig3@example.com",
        password="x",
        first_name="S",
        last_name="G",
        date_of_birth="1990-01-01",
    )
    s = UserOnboarding.objects.create(
        user=user,
        version=ver,
        status=UserOnboarding.Status.IN_PROGRESS,
        expires_at=timezone.now() + timedelta(days=30),
        is_current=True,
    )
    pdf = SimpleUploadedFile("shared.pdf", b"%PDF-1.0\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=pdf)
    ans1 = OnboardAnswer.objects.create(user_onboarding=s, question=q1, document=doc)
    OnboardAnswer.objects.create(user_onboarding=s, question=q2, document=doc)

    ans1.delete()
    assert StoredFile.objects.filter(pk=doc.pk).exists()
