import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from apps.files.models import StoredFile
from apps.onboarding.models import OnboardAnswer, OnboardQuestion, OnboardVersion, UserOnboarding
from apps.onboarding.services.onboarding_service import OnboardingService
from apps.users.models import User

MIN_PDF = b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.mark.django_db
def test_answers_post_400_without_active_version(registered_user, onboarding_version_with_wizard):
    OnboardVersion.objects.update(is_active=False)
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": 1, "answer_boolean": True},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_complete_post_400_without_active_version(registered_user, onboarding_version_with_wizard):
    OnboardVersion.objects.update(is_active=False)
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(reverse("onboarding-complete"), {}, format="json")
    assert res.status_code == 400


@pytest.mark.django_db
def test_yes_no_json_missing_answer_boolean(registered_user, onboarding_version_with_wizard):
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.YES_NO).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_file_question_rejects_explicit_answer_boolean(registered_user, onboarding_version_with_wizard):
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.FILE).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    pdf = SimpleUploadedFile("x.pdf", MIN_PDF, content_type="application/pdf")
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q.id), "answer_boolean": "true", "file": pdf},
        format="multipart",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_session_get_400_without_active_version(registered_user, onboarding_version_with_wizard):
    OnboardVersion.objects.update(is_active=False)
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.get(reverse("onboarding-session"))
    assert res.status_code == 400
    assert "detail" in res.data


@pytest.mark.django_db
def test_answers_allowed_for_pending_user(registered_user, onboarding_version_with_wizard):
    registered_user.status = User.Status.PENDING_APPROVAL
    registered_user.save(update_fields=["status"])
    q = OnboardQuestion.objects.filter(
        version=onboarding_version_with_wizard,
        type=OnboardQuestion.Type.YES_NO,
    ).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": True},
        format="json",
    )
    assert res.status_code == 200


@pytest.mark.django_db
def test_answers_allowed_for_rejected_user(registered_user, onboarding_version_with_wizard):
    OnboardingService.get_or_create_active_onboarding(registered_user)
    registered_user.status = User.Status.REJECTED
    registered_user.save(update_fields=["status"])
    q = OnboardQuestion.objects.filter(
        version=onboarding_version_with_wizard,
        type=OnboardQuestion.Type.YES_NO,
    ).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": False},
        format="json",
    )
    assert res.status_code == 200


@pytest.mark.django_db
def test_answers_allowed_for_active_user(registered_user, onboarding_version_with_wizard):
    OnboardingService.get_or_create_active_onboarding(registered_user)
    registered_user.status = User.Status.ACTIVE
    registered_user.is_active = True
    registered_user.save(update_fields=["status", "is_active"])
    q = OnboardQuestion.objects.filter(
        version=onboarding_version_with_wizard,
        type=OnboardQuestion.Type.YES_NO,
    ).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": True},
        format="json",
    )
    assert res.status_code == 200


@pytest.mark.django_db
def test_complete_incomplete_returns_missing_ids(registered_user, onboarding_version_with_wizard):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(reverse("onboarding-complete"), {}, format="json")
    assert res.status_code == 400
    assert "missing_question_ids" in res.data


@pytest.mark.django_db
def test_full_wizard_complete_flow(registered_user, onboarding_version_with_wizard):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    questions = list(
        OnboardQuestion.objects.filter(version=onboarding_version_with_wizard).order_by("order", "id")
    )
    for q in questions[:3]:
        r = client.post(
            reverse("onboarding-answers"),
            {"question_id": q.id, "answer_boolean": True},
            format="json",
        )
        assert r.status_code == 200, r.data
    pdf = SimpleUploadedFile("id.pdf", MIN_PDF, content_type="application/pdf")
    r = client.post(
        reverse("onboarding-answers"),
        {"question_id": questions[3].id, "file": pdf},
        format="multipart",
    )
    assert r.status_code == 200, r.data
    done = client.post(reverse("onboarding-complete"), {}, format="json")
    assert done.status_code == 200
    assert done.data["status"] == UserOnboarding.Status.COMPLETED
    registered_user.refresh_from_db()
    assert registered_user.status == User.Status.PENDING_APPROVAL


@pytest.mark.django_db
def test_answer_invalid_question_id(registered_user, onboarding_version_with_wizard):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": 999999, "answer_boolean": True},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_answer_question_wrong_version(registered_user, onboarding_version_with_wizard):
    other = OnboardVersion.objects.create(version="other-v", is_active=False)
    q_other = OnboardQuestion.objects.create(
        version=other,
        question_text="X?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q_other.id, "answer_boolean": True},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_yes_no_answer_clears_orphan_document(registered_user, onboarding_version_with_wizard):
    OnboardingService.get_or_create_active_onboarding(registered_user)
    s = UserOnboarding.objects.get(user=registered_user, is_current=True)
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.YES_NO).first()
    pdf = SimpleUploadedFile("orphan.pdf", MIN_PDF, content_type="application/pdf")
    doc = StoredFile.objects.create(file=pdf)
    OnboardAnswer.objects.create(user_onboarding=s, question=q, document=doc, answer_boolean=None)
    doc_pk = doc.pk
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": False},
        format="json",
    )
    assert res.status_code == 200
    assert not StoredFile.objects.filter(pk=doc_pk).exists()


@pytest.mark.django_db
def test_yes_no_with_file_rejected(registered_user, onboarding_version_with_wizard):
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.YES_NO).first()
    pdf = SimpleUploadedFile("x.pdf", MIN_PDF, content_type="application/pdf")
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": True, "file": pdf},
        format="multipart",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_file_question_missing_file(registered_user, onboarding_version_with_wizard):
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.FILE).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id},
        format="multipart",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_session_lists_file_name(registered_user, onboarding_version_with_wizard):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    q_file = OnboardQuestion.objects.filter(
        version=onboarding_version_with_wizard,
        type=OnboardQuestion.Type.FILE,
    ).first()
    client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q_file.id), "file": SimpleUploadedFile("named.pdf", MIN_PDF, content_type="application/pdf")},
        format="multipart",
    )
    sess = client.get(reverse("onboarding-session"))
    assert sess.status_code == 200
    file_q = next(x for x in sess.data["questions"] if x["type"] == "FILE")
    assert file_q["has_file"] is True
    assert file_q["file_name"] == "named.pdf"


@pytest.mark.django_db
def test_replace_file_deletes_old_pdf(registered_user, onboarding_version_with_wizard):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    q_file = OnboardQuestion.objects.filter(
        version=onboarding_version_with_wizard,
        type=OnboardQuestion.Type.FILE,
    ).first()
    client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q_file.id), "file": SimpleUploadedFile("a.pdf", MIN_PDF, content_type="application/pdf")},
        format="multipart",
    )
    first_doc_pk = OnboardAnswer.objects.get(question=q_file).document_id
    client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q_file.id), "file": SimpleUploadedFile("b.pdf", MIN_PDF, content_type="application/pdf")},
        format="multipart",
    )
    assert not StoredFile.objects.filter(pk=first_doc_pk).exists()


@pytest.mark.django_db
def test_second_file_question_hits_max_pdf_limit(registered_user, active_version):
    q1 = OnboardQuestion.objects.create(
        version=active_version,
        question_text="F1",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=1,
    )
    q2 = OnboardQuestion.objects.create(
        version=active_version,
        question_text="F2",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=2,
    )
    client = APIClient()
    client.force_authenticate(user=registered_user)
    pdf = SimpleUploadedFile("1.pdf", MIN_PDF, content_type="application/pdf")
    assert client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q1.id), "file": pdf},
        format="multipart",
    ).status_code == 200
    pdf2 = SimpleUploadedFile("2.pdf", MIN_PDF, content_type="application/pdf")
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": str(q2.id), "file": pdf2},
        format="multipart",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_answer_when_session_not_in_progress(registered_user, onboarding_version_with_wizard):
    OnboardingService.get_or_create_active_onboarding(registered_user)
    s = UserOnboarding.objects.get(user=registered_user, is_current=True)
    s.status = UserOnboarding.Status.COMPLETED
    s.save(update_fields=["status"])
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.YES_NO).first()
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(
        reverse("onboarding-answers"),
        {"question_id": q.id, "answer_boolean": False},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_complete_value_error_surfaces_as_validation(registered_user, onboarding_version_with_wizard):
    """Session not IN_PROGRESS should surface service ValueError via serializer."""
    OnboardingService.get_or_create_active_onboarding(registered_user)
    s = UserOnboarding.objects.get(user=registered_user, is_current=True)
    s.status = UserOnboarding.Status.COMPLETED
    s.save(update_fields=["status"])
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.post(reverse("onboarding-complete"), {}, format="json")
    assert res.status_code == 400
