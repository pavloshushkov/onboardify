"""Create a superuser from environment (or dev defaults). Safe to run multiple times."""

import os
from datetime import date

from django.core.management.base import BaseCommand

from apps.users.models import User


class Command(BaseCommand):
    help = "Ensures a superuser exists (idempotent). Credentials from env or dev defaults."

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@localhost").strip().lower()
        password_env = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        password = password_env if password_env is not None else email
        first_name = os.environ.get("DJANGO_SUPERUSER_FIRST_NAME", "Admin").strip() or "Admin"
        last_name = os.environ.get("DJANGO_SUPERUSER_LAST_NAME", "User").strip() or "User"
        dob_raw = os.environ.get("DJANGO_SUPERUSER_DATE_OF_BIRTH", "1990-01-01").strip()
        try:
            date_of_birth = date.fromisoformat(dob_raw)
        except ValueError as e:
            self.stderr.write(f"Invalid DJANGO_SUPERUSER_DATE_OF_BIRTH: {dob_raw!r}")
            raise SystemExit(1) from e

        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f"Superuser {email} already exists — skipped."))
            return

        User.objects.create_superuser(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
        )
        self.stdout.write(self.style.SUCCESS(f"Created superuser {email}"))
        if password_env is None:
            self.stdout.write(
                self.style.WARNING(
                    "Default password is set to the email. Set DJANGO_SUPERUSER_PASSWORD or change it in admin."
                )
            )
