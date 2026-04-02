from django.contrib import admin

from apps.onboarding.models import OnboardAnswer, OnboardQuestion, OnboardVersion, UserOnboarding


class OnboardQuestionInline(admin.TabularInline):
    model = OnboardQuestion
    extra = 0


@admin.register(OnboardVersion)
class OnboardVersionAdmin(admin.ModelAdmin):
    list_display = ("version", "is_active", "published_at")
    list_filter = ("is_active",)
    inlines = [OnboardQuestionInline]


@admin.register(UserOnboarding)
class UserOnboardingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "version", "status", "is_current", "started_at", "expires_at")
    list_filter = ("status", "is_current")
    raw_id_fields = ("user",)


@admin.register(OnboardAnswer)
class OnboardAnswerAdmin(admin.ModelAdmin):
    list_display = ("id", "user_onboarding", "question", "answer_boolean", "document", "created_at")
    raw_id_fields = ("user_onboarding", "question", "document")
