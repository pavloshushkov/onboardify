from django.db import OperationalError
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.onboarding.models import OnboardAnswer, UserOnboarding
from apps.onboarding.permissions import CanModifyOnboarding, CanReadOnboardingSession
from apps.onboarding.serializers import (
    OnboardingAnswerWriteSerializer,
    OnboardingCompleteSerializer,
    UserOnboardingSessionSerializer,
)
from apps.onboarding.services.onboarding_service import OnboardingService


class CurrentSessionView(APIView):
    permission_classes = [IsAuthenticated, CanReadOnboardingSession]

    def get(self, request):
        try:
            session = OnboardingService.get_or_create_active_onboarding(request.user)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except OperationalError:
            return Response(
                {"detail": "Database is busy. Please retry shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        session = (
            UserOnboarding.objects.filter(pk=session.pk)
            .select_related("version")
            .prefetch_related(
                "version__questions",
                Prefetch(
                    "answers",
                    queryset=OnboardAnswer.objects.select_related("question", "document"),
                ),
            )
            .first()
        )
        return Response(UserOnboardingSessionSerializer(session).data)


class OnboardingAnswerView(APIView):
    permission_classes = [IsAuthenticated, CanModifyOnboarding]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        try:
            session = OnboardingService.get_or_create_active_onboarding(request.user)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except OperationalError:
            return Response(
                {"detail": "Database is busy. Please retry shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        ser = OnboardingAnswerWriteSerializer(
            data=request.data,
            context={"request": request, "session": session},
        )
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response({"ok": True}, status=status.HTTP_200_OK)


class OnboardingCompleteView(APIView):
    permission_classes = [IsAuthenticated, CanModifyOnboarding]

    def post(self, request):
        try:
            session = OnboardingService.get_or_create_active_onboarding(request.user)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except OperationalError:
            return Response(
                {"detail": "Database is busy. Please retry shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        ser = OnboardingCompleteSerializer(
            data={},
            context={"request": request, "session": session},
        )
        ser.is_valid(raise_exception=True)
        ser.save()
        session.refresh_from_db()
        request.user.refresh_from_db()
        session = (
            UserOnboarding.objects.filter(pk=session.pk)
            .select_related("version")
            .prefetch_related(
                "version__questions",
                Prefetch(
                    "answers",
                    queryset=OnboardAnswer.objects.select_related("question", "document"),
                ),
            )
            .first()
        )
        return Response(
            UserOnboardingSessionSerializer(session).data,
            status=status.HTTP_200_OK,
        )
