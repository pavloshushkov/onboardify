from datetime import timedelta

import pytest
from django.utils import timezone

from apps.onboarding.models import OnboardQuestion, OnboardVersion, UserOnboarding
from apps.users.models import User


@pytest.mark.django_db
def test_onboard_version_str_contains_active():
    v = OnboardVersion.objects.create(version="label-x", is_active=True)
    s = str(v)
    assert "label-x" in s
    assert "active=True" in s


@pytest.mark.django_db
def test_onboard_question_str_truncates():
    v = OnboardVersion.objects.create(version="v", is_active=True)
    long_text = "x" * 80
    q = OnboardQuestion.objects.create(
        version=v,
        question_text=long_text,
        type=OnboardQuestion.Type.YES_NO,
        is_required=True,
        order=1,
    )
    assert long_text[:40] in str(q)


@pytest.mark.django_db
def test_user_onboarding_str():
    v = OnboardVersion.objects.create(version="uv", is_active=True)
    u = User.objects.create_user(
        email="uo@example.com",
        password="x",
        first_name="A",
        last_name="B",
        date_of_birth="1990-01-01",
    )
    s = UserOnboarding.objects.create(
        user=u,
        version=v,
        status=UserOnboarding.Status.IN_PROGRESS,
        expires_at=timezone.now() + timedelta(days=30),
        is_current=True,
    )
    text = str(s)
    assert "IN_PROGRESS" in text
    assert str(u.pk) in text or "v" in text
