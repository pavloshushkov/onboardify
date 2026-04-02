import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.onboarding.models import OnboardQuestion, OnboardVersion, UserOnboarding
from apps.onboarding.services.onboarding_service import (
    OnboardingIncompleteError,
    OnboardingService,
)
from apps.users.models import User


@pytest.mark.django_db
def test_get_active_version_none():
    assert OnboardingService.get_active_version() is None


@pytest.mark.django_db
def test_get_or_create_raises_without_active_version(registered_user):
    with pytest.raises(ValueError, match="No active onboarding"):
        OnboardingService.get_or_create_active_onboarding(registered_user)


@pytest.mark.django_db
def test_get_or_create_creates_session(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert s.status == UserOnboarding.Status.IN_PROGRESS
    assert s.version_id == onboarding_version_with_wizard.id
    assert s.is_current is True


@pytest.mark.django_db
def test_get_or_create_returns_same_session(registered_user, onboarding_version_with_wizard):
    s1 = OnboardingService.get_or_create_active_onboarding(registered_user)
    s2 = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert s1.pk == s2.pk


@pytest.mark.django_db
def test_get_or_create_expires_when_version_changes(registered_user, onboarding_version_with_wizard):
    s1 = OnboardingService.get_or_create_active_onboarding(registered_user)
    OnboardVersion.objects.filter(pk=onboarding_version_with_wizard.pk).update(is_active=False)
    v2 = OnboardVersion.objects.create(version="v2-new", is_active=True)
    OnboardQuestion.objects.create(
        version=v2,
        question_text="N?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    s2 = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert s2.pk != s1.pk
    s1.refresh_from_db()
    assert s1.status == UserOnboarding.Status.EXPIRED
    assert s1.is_current is False


@pytest.mark.django_db
def test_get_or_create_expires_past_expires_at(registered_user, expired_session):
    s_new = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert s_new.pk != expired_session.pk
    expired_session.refresh_from_db()
    assert expired_session.status == UserOnboarding.Status.EXPIRED


@pytest.mark.django_db
def test_pending_user_returns_completed_session(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    s.status = UserOnboarding.Status.COMPLETED
    s.save(update_fields=["status"])
    registered_user.status = User.Status.PENDING_APPROVAL
    registered_user.save(update_fields=["status"])
    again = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert again.pk == s.pk


@pytest.mark.django_db
def test_rejected_user_returns_current(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    registered_user.status = User.Status.REJECTED
    registered_user.save(update_fields=["status"])
    assert OnboardingService.get_or_create_active_onboarding(registered_user).pk == s.pk


@pytest.mark.django_db
def test_active_user_returns_completed_session(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    s.status = UserOnboarding.Status.COMPLETED
    s.save(update_fields=["status"])
    registered_user.status = User.Status.ACTIVE
    registered_user.is_active = True
    registered_user.save(update_fields=["status", "is_active"])
    assert OnboardingService.get_or_create_active_onboarding(registered_user).pk == s.pk


@pytest.mark.django_db
def test_complete_onboarding_success(registered_user, onboarding_version_with_wizard):
    from apps.onboarding.models import OnboardAnswer
    from apps.files.models import StoredFile
    from django.core.files.uploadedfile import SimpleUploadedFile

    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    questions = list(
        OnboardQuestion.objects.filter(version=onboarding_version_with_wizard).order_by("order", "id")
    )
    for q in questions[:3]:
        OnboardAnswer.objects.create(
            user_onboarding=s,
            question=q,
            answer_boolean=True,
        )
    q_pdf = questions[3]
    pdf = SimpleUploadedFile("x.pdf", b"%PDF-1.0\n%\xe2\xe3\xcf\xd3\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=pdf)
    OnboardAnswer.objects.create(user_onboarding=s, question=q_pdf, document=doc)

    out = OnboardingService.complete_onboarding(registered_user, s)
    assert out.status == UserOnboarding.Status.COMPLETED
    registered_user.refresh_from_db()
    assert registered_user.status == User.Status.PENDING_APPROVAL


@pytest.mark.django_db
def test_complete_onboarding_missing_raises(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    with pytest.raises(OnboardingIncompleteError) as exc:
        OnboardingService.complete_onboarding(registered_user, s)
    assert len(exc.value.missing_question_ids) == 4


@pytest.mark.django_db
def test_complete_onboarding_yes_no_null_counts_missing(registered_user, onboarding_version_with_wizard):
    from apps.onboarding.models import OnboardAnswer

    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    q = OnboardQuestion.objects.filter(version=onboarding_version_with_wizard, type=OnboardQuestion.Type.YES_NO).first()
    OnboardAnswer.objects.create(user_onboarding=s, question=q, answer_boolean=None)
    with pytest.raises(OnboardingIncompleteError) as exc:
        OnboardingService.complete_onboarding(registered_user, s)
    assert q.id in exc.value.missing_question_ids


@pytest.mark.django_db
def test_complete_onboarding_wrong_session_status(registered_user, onboarding_version_with_wizard):
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    s.status = UserOnboarding.Status.COMPLETED
    s.save(update_fields=["status"])
    with pytest.raises(ValueError, match="not in progress"):
        OnboardingService.complete_onboarding(registered_user, s)


@pytest.mark.django_db
def test_complete_onboarding_allowed_for_active_user(registered_user, onboarding_version_with_wizard):
    from apps.onboarding.models import OnboardAnswer
    from apps.files.models import StoredFile
    from django.core.files.uploadedfile import SimpleUploadedFile

    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    questions = list(
        OnboardQuestion.objects.filter(version=onboarding_version_with_wizard).order_by("order", "id")
    )
    for q in questions[:3]:
        OnboardAnswer.objects.create(user_onboarding=s, question=q, answer_boolean=True)
    pdf = SimpleUploadedFile("x.pdf", b"%PDF-1.0\n%\xe2\xe3\xcf\xd3\n", content_type="application/pdf")
    doc = StoredFile.objects.create(file=pdf)
    OnboardAnswer.objects.create(user_onboarding=s, question=questions[3], document=doc)

    registered_user.status = User.Status.ACTIVE
    registered_user.is_active = True
    registered_user.save(update_fields=["status", "is_active"])
    out = OnboardingService.complete_onboarding(registered_user, s)
    assert out.status == UserOnboarding.Status.COMPLETED


@pytest.mark.django_db
def test_complete_skips_optional_question(registered_user, active_version):
    from apps.onboarding.models import OnboardAnswer

    OnboardQuestion.objects.create(
        version=active_version,
        question_text="Req?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    OnboardQuestion.objects.create(
        version=active_version,
        question_text="Opt?",
        type=OnboardQuestion.Type.YES_NO,
        is_required=False,
        order=2,
    )
    s = OnboardingService.get_or_create_active_onboarding(registered_user)
    q1 = OnboardQuestion.objects.get(version=active_version, order=1)
    OnboardAnswer.objects.create(user_onboarding=s, question=q1, answer_boolean=True)
    OnboardingService.complete_onboarding(registered_user, s)


@pytest.mark.django_db
def test_get_or_create_recovers_after_integrity_error_retry(
    registered_user,
    onboarding_version_with_wizard,
    monkeypatch,
):
    from datetime import timedelta

    calls = {"count": 0}
    original_create = OnboardingService._create_session

    def flaky_create(user, version, now):
        calls["count"] += 1
        if calls["count"] == 1:
            UserOnboarding.objects.create(
                user=user,
                version=version,
                status=UserOnboarding.Status.IN_PROGRESS,
                expires_at=timezone.now() + timedelta(days=30),
                is_current=True,
            )
            raise IntegrityError("simulated concurrent create")
        return original_create(user, version, now)

    monkeypatch.setattr(OnboardingService, "_create_session", flaky_create)

    session = OnboardingService.get_or_create_active_onboarding(registered_user)
    assert session.is_current is True
    assert session.status == UserOnboarding.Status.IN_PROGRESS
    assert session.version_id == onboarding_version_with_wizard.id
    assert calls["count"] == 2
    assert UserOnboarding.objects.filter(user=registered_user, is_current=True).count() == 1
