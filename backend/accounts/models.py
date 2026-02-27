from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('faculty', 'Faculty'),
    )

    department = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    designation = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='faculty'
    )
    onboarding_status = models.CharField(
        max_length=20,
        choices=(
            ('created', 'Created'),
            ('invited', 'Invited'),
            ('active', 'Active'),
        ),
        default='created'
    )
    must_reset_password = models.BooleanField(default=True)


    def __str__(self):
        return self.username


class EmailOTP(models.Model):
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email} - {self.otp}"
