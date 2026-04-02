from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.files.models import StoredFile
from apps.onboarding.models import OnboardAnswer


@receiver(post_delete, sender=OnboardAnswer)
def delete_answer_document(sender, instance: OnboardAnswer, **kwargs) -> None:
    if instance.document_id:
        StoredFile.objects.filter(
            pk=instance.document_id,
            onboard_answers__isnull=True,
        ).delete()
