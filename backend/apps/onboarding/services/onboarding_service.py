from __future__ import annotations

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.onboarding.models import OnboardQuestion, OnboardVersion, UserOnboarding
from apps.users.models import User


class OnboardingIncompleteError(Exception):
    """Raised when required questions are missing; includes `missing_question_ids`."""

    def __init__(self, missing_question_ids: list[int]):
        self.missing_question_ids = missing_question_ids
        super().__init__("Incomplete onboarding answers")


class OnboardingService:
    @staticmethod
    def get_active_version() -> OnboardVersion | None:
        return OnboardVersion.objects.filter(is_active=True).first()

    @classmethod
    def get_or_create_active_onboarding(cls, user: User) -> UserOnboarding:
        # Retry once if concurrent request hits uniqueness constraint.
        for attempt in range(2):
            try:
                with transaction.atomic():
                    User.objects.select_for_update().only("pk").get(pk=user.pk)
                    active_version = cls.get_active_version()
                    if not active_version:
                        raise ValueError("No active onboarding version configured.")

                    current = (
                        UserOnboarding.objects.select_for_update()
                        .filter(user=user, is_current=True)
                        .select_related("version")
                        .first()
                    )

                    if (
                        user.status == User.Status.PENDING_APPROVAL
                        and current
                        and current.status == UserOnboarding.Status.COMPLETED
                    ):
                        return current

                    if user.status == User.Status.REJECTED and current is not None:
                        return current

                    if (
                        user.status == User.Status.ACTIVE
                        and current
                        and current.status == UserOnboarding.Status.COMPLETED
                    ):
                        return current

                    now = timezone.now()

                    if not current:
                        return cls._create_session(user, active_version, now)

                    if current.version_id != active_version.id or now > current.expires_at:
                        UserOnboarding.objects.filter(pk=current.pk).update(
                            status=UserOnboarding.Status.EXPIRED,
                            is_current=False,
                        )
                        return cls._create_session(user, active_version, now)

                    return current
            except IntegrityError:
                if attempt == 0:
                    continue
                current = (
                    UserOnboarding.objects.filter(user=user, is_current=True)
                    .select_related("version")
                    .first()
                )
                if current is not None:
                    return current
                raise

    @staticmethod
    def _create_session(user: User, version: OnboardVersion, now) -> UserOnboarding:
        UserOnboarding.objects.filter(user=user, is_current=True).update(
            is_current=False,
            status=UserOnboarding.Status.EXPIRED,
        )
        expires = now + timedelta(days=30)
        return UserOnboarding.objects.create(
            user=user,
            version=version,
            status=UserOnboarding.Status.IN_PROGRESS,
            expires_at=expires,
            is_current=True,
        )

    @classmethod
    def complete_onboarding(cls, user: User, session: UserOnboarding) -> UserOnboarding:
        if session.status != UserOnboarding.Status.IN_PROGRESS:
            raise ValueError("Session is not in progress.")

        questions = list(
            OnboardQuestion.objects.filter(version=session.version).order_by("order", "id")
        )
        answers = {
            a.question_id: a
            for a in session.answers.select_related("question").all()
        }

        missing_ids: list[int] = []
        for q in questions:
            if not q.is_required:
                continue
            ans = answers.get(q.id)
            if not ans:
                missing_ids.append(q.id)
                continue
            if q.type == OnboardQuestion.Type.YES_NO:
                if ans.answer_boolean is None:
                    missing_ids.append(q.id)
            elif q.type == OnboardQuestion.Type.FILE:
                if not ans.document_id:
                    missing_ids.append(q.id)

        if missing_ids:
            raise OnboardingIncompleteError(missing_ids)

        with transaction.atomic():
            session.status = UserOnboarding.Status.COMPLETED
            session.completed_at = timezone.now()
            session.save(update_fields=["status", "completed_at"])
            User.objects.filter(pk=user.pk).update(status=User.Status.PENDING_APPROVAL)

        session.refresh_from_db()
        user.refresh_from_db()
        return session
