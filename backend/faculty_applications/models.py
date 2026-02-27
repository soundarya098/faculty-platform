from django.db import models
from django.conf import settings


class FacultyApplication(models.Model):

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    mobile = models.CharField(max_length=20)

    # JSON fields
    form_data = models.JSONField(default=dict, blank=True)
    academics = models.JSONField(default=list, blank=True)
    publications = models.JSONField(default=list, blank=True)
    employment = models.JSONField(default=list, blank=True)
    referees = models.JSONField(default=list, blank=True)
    research = models.JSONField(default=list, blank=True)

    # Admin/Review fields
    verification = models.JSONField(default=dict, blank=True)
    admin_note = models.TextField(blank=True, null=True)
    applicant_remark = models.TextField(blank=True, null=True)

    status = models.CharField(
        max_length=50,
        default="draft",
        choices=[
            ("draft", "Draft"),
            ("pending", "Pending Review"),
            ("seen", "Seen"),
            ("need_correction", "Need Correction"),
            ("resubmitted", "Resubmitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
    )

    is_submitted = models.BooleanField(default=False)

    # Review Outcome Fields
    application_no = models.CharField(max_length=50, unique=True, null=True, blank=True)
    reject_reason = models.TextField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    correction_requested_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Auto-generate Application No if missing
        if not self.application_no:
             # Simple generation strategy: FAC-YYYY-ID (Requires ID, so might need second save or signal)
             # Better: FAC-{Year}-{Random/Seq}. For now using UUID-ish or just ID after save.
             # Actually, let's use a simpler approach: "FAC-2026-{id}" 
             # But ID is None on creation.
             pass 
        super().save(*args, **kwargs)
        
        if not self.application_no and self.id:
            import datetime
            year = datetime.date.today().year
            self.application_no = f"FAC-{year}-{self.id:04d}"
            FacultyApplication.objects.filter(id=self.id).update(application_no=self.application_no)


    def __str__(self):
        return f"{self.full_name} ({self.email})"


class CorrectionRequest(models.Model):
    """Tracks individual field-level correction requests from admin to faculty"""
    
    application = models.ForeignKey(
        FacultyApplication,
        on_delete=models.CASCADE,
        related_name='correction_requests'
    )
    field_name = models.CharField(max_length=100, help_text="Name of the field requiring correction")
    section_name = models.CharField(max_length=100, default="General", help_text="Section where this field belongs")
    admin_remark = models.TextField(help_text="Admin's feedback/instruction for this field")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_corrections'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False, help_text="Whether faculty has corrected this field")
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        # unique_together removed to allow multiple rounds of corrections for the same field

    def __str__(self):
        return f"{self.application.full_name} - {self.field_name}"


class CorrectionAuditLog(models.Model):
    """Complete audit trail of all correction-related actions"""
    
    ACTION_CHOICES = [
        ('correction_requested', 'Correction Requested'),
        ('field_corrected', 'Field Corrected'),
        ('resubmitted', 'Application Resubmitted'),
        ('approved_after_correction', 'Approved After Correction'),
    ]
    
    application = models.ForeignKey(
        FacultyApplication,
        on_delete=models.CASCADE,
        related_name='correction_audit_logs'
    )
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES)
    section_name = models.CharField(max_length=100, null=True, blank=True)
    field_name = models.CharField(max_length=100, null=True, blank=True)
    old_value = models.TextField(null=True, blank=True)
    new_value = models.TextField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.application.full_name} - {self.action_type} at {self.timestamp}"

class FacultyDocument(models.Model):
    """Stores actual document files as binary data in PostgreSQL"""
    
    application = models.ForeignKey(
        FacultyApplication,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=100)
    file_content = models.BinaryField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    user_id = models.IntegerField(null=True, blank=True) # Optional reference to user ID

    def __str__(self):
        return f"{self.file_name} for {self.application.full_name}"
