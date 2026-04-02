"""Shared pytest fixtures for the backend."""

from __future__ import annotations

import pytest
from django.utils import timezone

from apps.onboarding.models import OnboardQuestion, OnboardVersion
from apps.users.models import User


@pytest.fixture
def active_version(db) -> OnboardVersion:
    return OnboardVersion.objects.create(version="v-fixture", is_active=True)


@pytest.fixture
def registered_user(db) -> User:
    user = User.objects.create_user(
        email="registered@example.com",
        password="TestPass123!",
        first_name="Reg",
        last_name="User",
        date_of_birth="1990-05-05",
    )
    user.status = User.Status.REGISTERED
    user.save(update_fields=["status"])
    return user


@pytest.fixture
def onboarding_version_with_wizard(db) -> OnboardVersion:
    """3x YES_NO + 1x FILE onboarding template, all required."""
    v = OnboardVersion.objects.create(version="v-wizard", is_active=True)
    for order, text in (
        (1, "Q1?"),
        (2, "Q2?"),
        (3, "Q3?"),
    ):
        OnboardQuestion.objects.create(
            version=v,
            question_text=text,
            type=OnboardQuestion.Type.YES_NO,
            is_required=True,
            order=order,
        )
    OnboardQuestion.objects.create(
        version=v,
        question_text="PDF?",
        type=OnboardQuestion.Type.FILE,
        is_required=True,
        order=4,
    )
    return v


@pytest.fixture
def expired_session(registered_user, onboarding_version_with_wizard):
    from datetime import timedelta

    from apps.onboarding.models import UserOnboarding

    return UserOnboarding.objects.create(
        user=registered_user,
        version=onboarding_version_with_wizard,
        status=UserOnboarding.Status.IN_PROGRESS,
        expires_at=timezone.now() - timedelta(days=1),
        is_current=True,
    )
