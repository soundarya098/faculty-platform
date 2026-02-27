from django.core.mail import send_mail
from django.conf import settings

def send_faculty_invite(email):
    send_mail(
        subject="Faculty Portal Invitation",
        message=(
            "You are invited to join the Faculty Onboarding Portal.\n\n"
            "Login: http://localhost:8000/login/"
        ),
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[email],
        fail_silently=False,
    )
