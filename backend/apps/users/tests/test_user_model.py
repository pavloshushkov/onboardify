import pytest

from apps.users.models import User


@pytest.mark.django_db
def test_create_user_requires_email():
    with pytest.raises(ValueError, match="Email is required"):
        User.objects.create_user(
            email="",
            password="x",
            first_name="A",
            last_name="B",
            date_of_birth="1990-01-01",
        )


@pytest.mark.django_db
def test_create_superuser_requires_staff_flag():
    with pytest.raises(ValueError, match="is_staff"):
        User.objects.create_superuser(
            email="s@example.com",
            password="x",
            first_name="A",
            last_name="B",
            date_of_birth="1990-01-01",
            is_staff=False,
        )


@pytest.mark.django_db
def test_create_superuser_requires_superuser_flag():
    with pytest.raises(ValueError, match="is_superuser"):
        User.objects.create_superuser(
            email="s2@example.com",
            password="x",
            first_name="A",
            last_name="B",
            date_of_birth="1990-01-01",
            is_superuser=False,
        )


@pytest.mark.django_db
def test_user_str_is_email():
    u = User.objects.create_user(
        email="str@example.com",
        password="x",
        first_name="A",
        last_name="B",
        date_of_birth="1990-01-01",
    )
    assert str(u) == "str@example.com"
