from django.contrib.auth.backends import ModelBackend

from apps.users.models import User


class StatusAwareModelBackend(ModelBackend):
    """HLD: is_active=False until ACTIVE; still allow login for REGISTERED/PENDING/REJECTED."""

    def user_can_authenticate(self, user) -> bool:
        if user.status in (
            User.Status.REGISTERED,
            User.Status.PENDING_APPROVAL,
            User.Status.REJECTED,
        ):
            return True
        return super().user_can_authenticate(user)
