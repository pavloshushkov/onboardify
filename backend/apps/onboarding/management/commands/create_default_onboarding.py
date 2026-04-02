import uuid

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.onboarding.models import OnboardQuestion, OnboardVersion

PDF_PASSPORT_TEXT = "Upload a PDF of your passport or national ID (photo side)."

YES_NO_ITEMS = (
    (1, "Are you a citizen of Ukraine?"),
    (2, "Do you consent to personal data processing?"),
    (3, "Do you confirm the provided information is accurate?"),
)


def _active_matches_template() -> bool:
    active = OnboardVersion.objects.filter(is_active=True).first()
    if not active:
        return False
    qs = list(OnboardQuestion.objects.filter(version=active).order_by("order", "id"))
    if len(qs) != 4:
        return False
    for i, (order, text) in enumerate(YES_NO_ITEMS):
        q = qs[i]
        if q.order != order or q.type != OnboardQuestion.Type.YES_NO or q.question_text != text:
            return False
    last = qs[3]
    if (
        last.order != 4
        or last.type != OnboardQuestion.Type.FILE
        or last.question_text != PDF_PASSPORT_TEXT
    ):
        return False
    return True


class Command(BaseCommand):
    help = (
        "Create default onboarding: 3 YES/NO questions and 1 PDF upload question. "
        "Skips when active onboarding already matches template unless --force is used."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Always deactivate current active onboarding and create a new one.",
        )

    def handle(self, *args, **options):
        force = options["force"]
        if not force and _active_matches_template():
            self.stdout.write("Active version already matches 3x YES/NO + 4th PDF question; skipping.")
            return

        with transaction.atomic():
            OnboardVersion.objects.filter(is_active=True).update(is_active=False)
            ver_label = "default-onboarding"
            if OnboardVersion.objects.filter(version=ver_label).exists():
                ver_label = f"default-onboarding-{uuid.uuid4().hex[:8]}"
            v = OnboardVersion.objects.create(
                version=ver_label,
                is_active=True,
                published_at=timezone.now(),
            )
            rows = [
                OnboardQuestion(
                    version=v,
                    question_text=text,
                    type=OnboardQuestion.Type.YES_NO,
                    is_required=True,
                    order=order,
                )
                for order, text in YES_NO_ITEMS
            ]
            rows.append(
                OnboardQuestion(
                    version=v,
                    question_text=PDF_PASSPORT_TEXT,
                    type=OnboardQuestion.Type.FILE,
                    is_required=True,
                    order=4,
                )
            )
            OnboardQuestion.objects.bulk_create(rows)

        self.stdout.write(
            self.style.SUCCESS(
                f"Active version '{v.version}': 3x YES/NO and 4th question is passport/ID PDF upload."
            )
        )
