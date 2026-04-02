from rest_framework.permissions import BasePermission


class CanReadOnboardingSession(BasePermission):
    """Any authenticated user may read their session (incl. PENDING read-only)."""

    def has_permission(self, request, view) -> bool:
        return request.user and request.user.is_authenticated


class CanModifyOnboarding(BasePermission):
    """Any authenticated user may submit answers/complete for IN_PROGRESS session."""

    def has_permission(self, request, view) -> bool:
        return request.user and request.user.is_authenticated
