#!/bin/sh
set -e
if [ -n "$DJANGO_DB_PATH" ]; then
  mkdir -p "$(dirname "$DJANGO_DB_PATH")"
fi
if [ -n "$DJANGO_MEDIA_ROOT" ]; then
  mkdir -p "$DJANGO_MEDIA_ROOT"
fi
uv run python manage.py migrate --noinput
uv run python manage.py create_default_superuser
uv run python manage.py create_default_onboarding
exec uv run python manage.py runserver 0.0.0.0:8000
