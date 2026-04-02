from django.conf import settings
from django.db import models


class OnboardVersion(models.Model):
    version = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=False, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"],
                condition=models.Q(is_active=True),
                name="unique_single_active_onboard_version",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.version} (active={self.is_active})"


class OnboardQuestion(models.Model):
    class Type(models.TextChoices):
        YES_NO = "YES_NO", "Yes/No"
        FILE = "FILE", "File (PDF)"

    version = models.ForeignKey(
        OnboardVersion,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    question_text = models.TextField()
    type = models.CharField(max_length=16, choices=Type.choices)
    is_required = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["version_id", "order", "id"]

    def __str__(self) -> str:
        return f"{self.version.version}: {self.question_text[:40]}"


class UserOnboarding(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        COMPLETED = "COMPLETED", "Completed"
        EXPIRED = "EXPIRED", "Expired"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="onboardings",
    )
    version = models.ForeignKey(
        OnboardVersion,
        on_delete=models.PROTECT,
        related_name="user_sessions",
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    is_current = models.BooleanField(default=True, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_current=True),
                name="unique_current_user_onboarding",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} v{self.version_id} {self.status}"


class OnboardAnswer(models.Model):
    user_onboarding = models.ForeignKey(
        UserOnboarding,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    question = models.ForeignKey(
        OnboardQuestion,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    answer_boolean = models.BooleanField(null=True, blank=True)
    document = models.ForeignKey(
        "files.StoredFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="onboard_answers",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user_onboarding", "question"],
                name="unique_answer_per_question",
            ),
        ]
