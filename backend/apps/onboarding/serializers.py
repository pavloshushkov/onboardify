from pathlib import Path

from django.db import transaction
from rest_framework import serializers

from apps.files.models import StoredFile
from apps.files.validators import validate_onboarding_pdf
from apps.onboarding.constants import MAX_PDF_FILES_PER_ONBOARDING_SESSION
from apps.onboarding.models import OnboardAnswer, OnboardQuestion, UserOnboarding
from apps.onboarding.services.onboarding_service import (
    OnboardingIncompleteError,
    OnboardingService,
)


class OnboardQuestionAnswerSerializer(serializers.ModelSerializer):
    answer_boolean = serializers.SerializerMethodField()
    has_file = serializers.SerializerMethodField()
    file_name = serializers.SerializerMethodField()

    class Meta:
        model = OnboardQuestion
        fields = (
            "id",
            "question_text",
            "type",
            "is_required",
            "order",
            "answer_boolean",
            "has_file",
            "file_name",
        )

    def get_answer_boolean(self, obj: OnboardQuestion):
        ans = self.context.get("answers", {}).get(obj.id)
        return ans.answer_boolean if ans else None

    def get_has_file(self, obj: OnboardQuestion) -> bool:
        ans = self.context.get("answers", {}).get(obj.id)
        return bool(ans and ans.document_id)

    def get_file_name(self, obj: OnboardQuestion) -> str | None:
        ans = self.context.get("answers", {}).get(obj.id)
        if not ans or not ans.document_id:
            return None
        doc = getattr(ans, "document", None)
        if not doc or not doc.file:
            return None
        return Path(doc.file.name).name


class UserOnboardingSessionSerializer(serializers.ModelSerializer):
    version_label = serializers.CharField(source="version.version", read_only=True)
    questions = serializers.SerializerMethodField()
    max_pdf_files_per_session = serializers.SerializerMethodField()

    class Meta:
        model = UserOnboarding
        fields = (
            "id",
            "version_label",
            "status",
            "started_at",
            "completed_at",
            "expires_at",
            "is_current",
            "max_pdf_files_per_session",
            "questions",
        )
        read_only_fields = fields

    def get_max_pdf_files_per_session(self, obj: UserOnboarding) -> int:
        return MAX_PDF_FILES_PER_ONBOARDING_SESSION

    def get_questions(self, obj: UserOnboarding):
        answers = {a.question_id: a for a in obj.answers.all()}
        prefetched = getattr(obj.version, "_prefetched_objects_cache", {})
        if "questions" in prefetched:
            qs = obj.version.questions.all()
        else:
            qs = OnboardQuestion.objects.filter(version=obj.version).order_by("order", "id")
        return OnboardQuestionAnswerSerializer(
            qs,
            many=True,
            context={**self.context, "answers": answers},
        ).data


class OnboardingAnswerWriteSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    # For multipart requests, missing value may be coerced to False by HTML defaults.
    # allow_null preserves "not provided" semantics for FILE answers.
    answer_boolean = serializers.BooleanField(required=False, allow_null=True)
    file = serializers.FileField(required=False, write_only=True)

    def validate(self, attrs):
        qid = attrs["question_id"]
        try:
            question = OnboardQuestion.objects.select_related("version").get(pk=qid)
        except OnboardQuestion.DoesNotExist as exc:
            raise serializers.ValidationError({"question_id": "Invalid question."}) from exc

        session: UserOnboarding = self.context["session"]
        if question.version_id != session.version_id:
            raise serializers.ValidationError({"question_id": "Question does not belong to this version."})

        if question.type == OnboardQuestion.Type.YES_NO:
            if attrs.get("answer_boolean") is None:
                raise serializers.ValidationError({"answer_boolean": "This field is required for YES_NO."})
            if attrs.get("file"):
                raise serializers.ValidationError({"file": "Must not upload file for YES_NO."})
        elif question.type == OnboardQuestion.Type.FILE:
            f = attrs.get("file")
            if not f:
                raise serializers.ValidationError({"file": "PDF file is required for FILE question."})
            validate_onboarding_pdf(f)
            if attrs.get("answer_boolean") is not None:
                raise serializers.ValidationError({"answer_boolean": "Must not set for FILE question."})

        attrs["_question"] = question
        return attrs

    def save(self, **kwargs):
        session: UserOnboarding = self.context["session"]
        question: OnboardQuestion = self.validated_data["_question"]

        if session.status != UserOnboarding.Status.IN_PROGRESS:
            raise serializers.ValidationError("Session is not in progress.")

        with transaction.atomic():
            answer, _ = OnboardAnswer.objects.select_for_update().get_or_create(
                user_onboarding=session,
                question=question,
                defaults={},
            )
            if question.type == OnboardQuestion.Type.FILE:
                file_count_other_answers = (
                    OnboardAnswer.objects.select_for_update()
                    .filter(
                        user_onboarding=session,
                        question__type=OnboardQuestion.Type.FILE,
                        document__isnull=False,
                    )
                    .exclude(pk=answer.pk)
                    .count()
                )
                if not answer.document_id and file_count_other_answers >= MAX_PDF_FILES_PER_ONBOARDING_SESSION:
                    raise serializers.ValidationError(
                        f"Maximum {MAX_PDF_FILES_PER_ONBOARDING_SESSION} PDF files per onboarding session."
                    )

            if question.type == OnboardQuestion.Type.YES_NO:
                answer.answer_boolean = self.validated_data["answer_boolean"]
                old_doc = answer.document_id
                answer.document = None
                answer.save()
                if old_doc:
                    StoredFile.objects.filter(pk=old_doc, onboard_answers__isnull=True).delete()
            else:
                old_doc = answer.document_id
                doc = StoredFile.objects.create(file=self.validated_data["file"])
                answer.document = doc
                answer.answer_boolean = None
                answer.save()
                if old_doc:
                    StoredFile.objects.filter(pk=old_doc, onboard_answers__isnull=True).delete()

        return answer


class OnboardingCompleteSerializer(serializers.Serializer):
    def save(self, **kwargs):
        user = self.context["request"].user
        session: UserOnboarding = self.context["session"]
        try:
            return OnboardingService.complete_onboarding(user, session)
        except OnboardingIncompleteError as e:
            raise serializers.ValidationError(
                {
                    "detail": "Please answer all required questions.",
                    "missing_question_ids": e.missing_question_ids,
                }
            ) from e
        except ValueError as e:
            raise serializers.ValidationError(str(e)) from e
