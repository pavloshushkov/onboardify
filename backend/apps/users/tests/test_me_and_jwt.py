import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.users.models import User


@pytest.mark.django_db
def test_me_requires_authentication():
    client = APIClient()
    res = client.get(reverse("users-me"))
    assert res.status_code == 401


@pytest.mark.django_db
def test_me_returns_profile(registered_user):
    client = APIClient()
    client.force_authenticate(user=registered_user)
    res = client.get(reverse("users-me"))
    assert res.status_code == 200
    assert res.data["email"] == registered_user.email
    assert res.data["status"] == User.Status.REGISTERED


@pytest.mark.django_db
def test_jwt_obtain_pair_with_email(registered_user):
    client = APIClient()
    url = reverse("token_obtain_pair")
    res = client.post(
        url,
        {"email": registered_user.email, "password": "TestPass123!"},
        format="json",
    )
    assert res.status_code == 200
    assert "access" in res.data
    assert "refresh" in res.data


@pytest.mark.django_db
def test_jwt_obtain_pair_invalid_password(registered_user):
    client = APIClient()
    res = client.post(
        reverse("token_obtain_pair"),
        {"email": registered_user.email, "password": "wrong"},
        format="json",
    )
    assert res.status_code == 401
