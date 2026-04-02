from django.urls import path

from apps.onboarding.views import CurrentSessionView, OnboardingAnswerView, OnboardingCompleteView

urlpatterns = [
    path("session/", CurrentSessionView.as_view(), name="onboarding-session"),
    path("session/answers/", OnboardingAnswerView.as_view(), name="onboarding-answers"),
    path("session/complete/", OnboardingCompleteView.as_view(), name="onboarding-complete"),
]
