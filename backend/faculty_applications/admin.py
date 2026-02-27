from django.contrib import admin
from django.core.mail import send_mail
from django.conf import settings

from .models import FacultyApplication


@admin.register(FacultyApplication)
class FacultyApplicationAdmin(admin.ModelAdmin):

    # ✅ Show only fields that actually exist
    list_display = (
        "full_name",
        "email",
        "mobile",
        "status",
        "is_submitted",
        "created_at",
    )

    list_filter = (
        "status",
        "is_submitted",
        "created_at",
    )

    search_fields = (
        "full_name",
        "email",
        "mobile",
    )

    readonly_fields = ("created_at", "updated_at")

    ordering = ("-updated_at",)

    actions = [
        "mark_seen",
        "mark_accepted",
        "mark_rejected",
        "send_invite_email",
    ]

    # ================= ACTIONS =================

    def mark_seen(self, request, queryset):
        queryset.update(status="Pending Review")
        self.message_user(request, "Marked as Pending Review")

    def mark_accepted(self, request, queryset):
        queryset.update(status="Accepted")
        self.message_user(request, "Marked as Accepted")

    def mark_rejected(self, request, queryset):
        queryset.update(status="Rejected")
        self.message_user(request, "Marked as Rejected")

    def send_invite_email(self, request, queryset):
        for app in queryset:
            send_mail(
                subject="Faculty Recruitment – Invitation",
                message=(
                    f"Dear {app.full_name},\n\n"
                    "You have been shortlisted for the next stage of the Faculty Recruitment process.\n\n"
                    "Please log in to the portal using your registered email.\n\n"
                    "Regards,\n"
                    "University Recruitment Team"
                ),
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[app.email],
                fail_silently=False,
            )
        self.message_user(request, "Invitation emails sent successfully.")

    send_invite_email.short_description = "Send invitation email to selected applicants"
