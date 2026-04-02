from io import StringIO

import pytest
from django.core.management import call_command

from apps.onboarding.models import OnboardQuestion, OnboardVersion


@pytest.mark.django_db
def test_seed_onboarding_skip_when_template_matches():
    call_command("create_default_onboarding", force=True)
    out = StringIO()
    call_command("create_default_onboarding", stdout=out)
    assert "skipping" in out.getvalue()


@pytest.mark.django_db
def test_seed_onboarding_reseeds_when_template_text_mismatch():
    call_command("create_default_onboarding", force=True)
    q = OnboardQuestion.objects.filter(version__is_active=True, order=1).first()
    q.question_text = "tampered"
    q.save(update_fields=["question_text"])
    out = StringIO()
    call_command("create_default_onboarding", stdout=out)
    assert "Active version" in out.getvalue() or "default-onboarding" in out.getvalue()


@pytest.mark.django_db
def test_seed_onboarding_force_creates_new_active_version():
    call_command("create_default_onboarding", force=True)
    v1 = OnboardVersion.objects.filter(is_active=True).first()
    assert v1 is not None
    call_command("create_default_onboarding", force=True)
    v2 = OnboardVersion.objects.filter(is_active=True).first()
    assert v2 is not None
    assert v2.pk != v1.pk
    assert OnboardQuestion.objects.filter(version=v2).count() == 4
