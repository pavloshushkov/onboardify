import pytest
from django.contrib.auth.backends import ModelBackend

from apps.users.backends import StatusAwareModelBackend
from apps.users.models import User


@pytest.mark.django_db
def test_status_aware_backend_allows_registered_inactive_user():
    backend = StatusAwareModelBackend()
    user = User.objects.create_user(
        email="b@example.com",
        password="x",
        first_name="A",
        last_name="B",
        date_of_birth="1990-01-01",
    )
    user.status = User.Status.REGISTERED
    user.is_active = False
    user.save(update_fields=["status", "is_active"])
    assert backend.user_can_authenticate(user) is True


@pytest.mark.django_db
def test_status_aware_backend_allows_pending_and_rejected():
    backend = StatusAwareModelBackend()
    for status in (User.Status.PENDING_APPROVAL, User.Status.REJECTED):
        u = User(
            email=f"{status}@example.com",
            first_name="T",
            last_name="T",
            date_of_birth="1990-01-01",
            status=status,
            is_active=False,
        )
        u.set_password("x")
        u.save()
        assert backend.user_can_authenticate(u) is True


@pytest.mark.django_db
def test_status_aware_backend_delegates_active_user():
    backend = StatusAwareModelBackend()
    user = User.objects.create_user(
        email="active@example.com",
        password="x",
        first_name="A",
        last_name="B",
        date_of_birth="1990-01-01",
    )
    user.status = User.Status.ACTIVE
    user.is_active = True
    user.save(update_fields=["status", "is_active"])
    assert backend.user_can_authenticate(user) is ModelBackend().user_can_authenticate(user)
