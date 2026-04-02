from io import StringIO

import pytest
from django.core.management import call_command

from apps.users.models import User


@pytest.mark.django_db
def test_create_default_superuser_creates_once():
    out = StringIO()
    call_command("create_default_superuser", stdout=out)
    assert User.objects.filter(email="admin@localhost", is_superuser=True).exists()
    out2 = StringIO()
    call_command("create_default_superuser", stdout=out2)
    assert "already exists" in out2.getvalue().lower()


@pytest.mark.django_db
def test_create_default_superuser_invalid_dob_exits(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_DATE_OF_BIRTH", "not-a-date")
    err = StringIO()
    with pytest.raises(SystemExit):
        call_command("create_default_superuser", stderr=err)
    assert "Invalid" in err.getvalue() or "invalid" in err.getvalue().lower()


@pytest.mark.django_db
def test_create_default_superuser_custom_env(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_EMAIL", "custom.admin@test.local")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "CustomSecret123!")
    monkeypatch.setenv("DJANGO_SUPERUSER_FIRST_NAME", "  ")
    monkeypatch.setenv("DJANGO_SUPERUSER_LAST_NAME", "  ")
    out = StringIO()
    call_command("create_default_superuser", stdout=out)
    u = User.objects.get(email="custom.admin@test.local")
    assert u.is_superuser
    assert u.first_name == "Admin"
    assert u.last_name == "User"
