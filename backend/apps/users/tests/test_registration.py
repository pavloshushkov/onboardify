import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.users.models import User


@pytest.mark.django_db
def test_register_creates_inactive_registered_user():
    client = APIClient()
    url = reverse("auth-register")
    res = client.post(
        url,
        {
            "email": "a@example.com",
            "password": "testpass123",
            "first_name": "A",
            "last_name": "B",
            "date_of_birth": "1990-01-15",
        },
        format="json",
    )
    assert res.status_code == 201
    u = User.objects.get(email="a@example.com")
    assert u.status == User.Status.REGISTERED
    assert u.is_active is False


@pytest.mark.django_db
def test_register_rejects_short_password():
    client = APIClient()
    res = client.post(
        reverse("auth-register"),
        {
            "email": "short@example.com",
            "password": "short",
            "first_name": "A",
            "last_name": "B",
            "date_of_birth": "1990-01-15",
        },
        format="json",
    )
    assert res.status_code == 400
