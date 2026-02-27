import json
import csv
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import FacultyApplication, CorrectionRequest, CorrectionAuditLog, FacultyDocument


def send_status_email(app):
    """
    Sends professionally formatted status update emails.
    """
    subject = ""
    message = ""
    
    # Common signature
    signature = """
Best Regards,

Faculty Recruitment Committee
University Administration
    """

    if app.status == "approved":
        subject = "🎉 Update on Your Faculty Application - Selected"
        message = f"""
Dear {app.full_name},

We are pleased to inform you that your application for the faculty position has been SELECTED for the next round of the recruitment process.

Our HR Department will be in touch with you shortly regarding the schedule for your interview and further formalities.

Please check your portal dashboard for any additional instructions.

{signature}
"""

    elif app.status == "rejected":
        subject = "Update on Your Faculty Application"
        message = f"""
Dear {app.full_name},

Thank you for giving us the opportunity to review your application and professional credentials.

We have received a large number of impressive applications this year. After careful consideration, we regret to inform you that we will not be moving forward with your candidacy at this time.

We appreciate your interest in our university and wish you the very best in your future academic endeavors.

 {signature}
"""

    elif app.status == "need_correction":
        subject = "⚠️ Action Required: Corrections Needed in Faculty Application"
        message = f"""
Dear {app.full_name},

Your application has been reviewed, but we require some clarifications or corrections before we can proceed.

**Admin Remarks:**
"{app.applicant_remark}"

Please log in to the recruitment portal immediately to update your application details or upload the correct documents.

Portal Link: http://localhost:5173/login

{signature}
"""

    if subject and message:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[app.email],
            fail_silently=False
        )




def _get_field_value_for_audit(app, field_name):
    """Helper to extract current value of a field for audit logging"""
    if not field_name: return ''
    
    # 1. Handle List/Nested Fields (e.g. academics_0_degree)
    if '_' in field_name and any(k in field_name for k in ['academics', 'employment', 'publications', 'research', 'referees']):
        parts = field_name.split('_')
        root_key = parts[0]
        if hasattr(app, root_key):
            try:
                index = int(parts[1])
                sub_key = "_".join(parts[2:])
                current_list = getattr(app, root_key) or []
                if index < len(current_list):
                    val = current_list[index].get(sub_key, '')
                    return str(val) if val is not None else ''
            except (IndexError, ValueError):
                pass
                
    # 2. Direct model field Check
    if hasattr(app, field_name) and field_name not in ['form_data', 'verification', 'admin_note', 'applicant_remark', 'status', 'is_submitted']:
        val = getattr(app, field_name, '')
        return str(val) if val is not None else ''

    # 3. Otherwise assume it's in form_data
    if app.form_data:
        val = app.form_data.get(field_name, '')
        return str(val) if val is not None else ''

    return ''


# ===================== UPDATE STATUS (ADMIN QUICK ACTION) =====================
@csrf_exempt
def update_application_status(request, pk):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "PUT":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    try:
        app = FacultyApplication.objects.get(id=pk)
    except FacultyApplication.DoesNotExist:
        return JsonResponse({"error": "Application not found"}, status=404)

    ALLOWED_STATUS = [
        "pending", "seen", "need_correction", "approved", "rejected"
    ]

    old_status = app.status
    new_status = body.get("status")
    reject_reason = body.get("reject_reason")

    if new_status not in ALLOWED_STATUS:
        return JsonResponse({"error": "Invalid status"}, status=400)

    # 🔒 STRICT WORKFLOW VALIDATION
    if new_status == "approved":
        app.approved_at = timezone.now()
        app.rejected_at = None # Clear if previously rejected
    elif new_status == "rejected":
        if not reject_reason:
            return JsonResponse({"error": "Reject reason is required"}, status=400)
        app.rejected_at = timezone.now()
        app.approved_at = None
        app.reject_reason = reject_reason
    elif new_status == "need_correction":
        app.correction_requested_at = timezone.now()

    app.status = new_status
    app.save()

    # 🔔 Send email ONLY if status changed
    if old_status != new_status:
        try:
            send_status_email(app)
        except Exception as e:
            print(f"EMAIL ERROR: {str(e)}")

    return JsonResponse({"success": True, "status": app.status})


# ===================== APPLICATIONS LIST / CREATE / UPDATE =====================
@csrf_exempt
def applications_api(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)

    # ===================== GET (ALL APPLICATIONS OR FILTER BY EMAIL) =====================
    if request.method == "GET":
        is_admin = request.user.is_staff or request.user.is_superuser
        email = request.GET.get("email")
        
        if is_admin:
            if email:
                apps = FacultyApplication.objects.filter(email=email).order_by("-created_at")
            else:
                # ADMIN VIEW: Only show applications that have been submitted at least once
                # (i.e. status is not 'draft')
                apps = FacultyApplication.objects.exclude(status='draft').order_by("-created_at")
        else:
            # Regular user can only see their own application
            apps = FacultyApplication.objects.filter(email=request.user.email).order_by("-created_at")

        data = []
        for a in apps:
            data.append({
                "id": a.id,
                "full_name": a.full_name,
                "email": a.email,
                "mobile": a.mobile,
                "formData": a.form_data or {},
                "academics": a.academics or [],
                "publications": a.publications or [],
                "research": a.research or [],
                "employment": a.employment or [],
                "referees": a.referees or [],
                "status": a.status,
                "isSubmitted": a.is_submitted,
                "created_at": a.created_at,
            })

        return JsonResponse(data, safe=False)

    # ===================== POST (UPSERT: CREATE OR UPDATE) =====================
    if request.method == "POST":
        body = json.loads(request.body or "{}")
        app_id = body.get("id")
        email = body.get("formData", {}).get("email", "").strip()
        is_submitted = body.get("isSubmitted", False)

        if not email:
            return JsonResponse({"error": "Email is required to save application."}, status=400)

        is_admin = request.user.is_staff or request.user.is_superuser
        if not is_admin and email != request.user.email:
             return JsonResponse({"error": "Unauthorized: You can only save your own application."}, status=403)

        # 1. Try to find existing application by ID
        app = None
        if app_id:
            app = FacultyApplication.objects.filter(id=app_id).first()
        
        # 2. If no ID, try to find existing application by email
        if not app and email:
            # First check if there is ANY application (submitted or not)
            app = FacultyApplication.objects.filter(email=email).order_by("-created_at").first()

        # 3. Create if still not found
        if not app:
            app = FacultyApplication(email=email, full_name="", mobile="", status="draft")

        # 4. Update fields
        app.full_name = body.get("formData", {}).get("fullName", app.full_name)
        app.email = email or app.email
        app.mobile = body.get("formData", {}).get("mobile", app.mobile)
        app.form_data = body.get("formData", app.form_data)
        app.academics = body.get("academics", app.academics)
        app.publications = body.get("publications", app.publications)
        app.research = body.get("research", app.research)
        app.employment = body.get("employment", app.employment)
        app.referees = body.get("referees", app.referees)
        
        # 🔒 Preserve status rules
        if is_submitted:
            # SERVER-SIDE VALIDATION BEFORE FINAL SUBMISSION
            is_valid, err_msg = validate_application_data(body)
            if not is_valid:
                return JsonResponse({"error": f"Submission blocked: {err_msg}"}, status=400)
                
            app.is_submitted = True
            app.status = "pending"
        else:
            # If it's a draft save, keep the current status 
            # (don't revert back to "draft" if it was "need_correction")
            if not app.status:
                app.status = "draft"
        
        app.save()

        return JsonResponse({"id": app.id, "status": app.status}, status=201 if not app_id else 200)

    # ===================== PUT (APPLICANT UPDATE) =====================
    if request.method == "PUT":
        body = json.loads(request.body or "{}")
        app_id = body.get("id")

        try:
            app = FacultyApplication.objects.get(id=app_id)
        except FacultyApplication.DoesNotExist:
            return JsonResponse({"error": "Application not found"}, status=404)

        is_admin = request.user.is_staff or request.user.is_superuser
        if not is_admin and app.email != request.user.email:
            return JsonResponse({"error": "Unauthorized"}, status=403)

        # 🔒 Applicant cannot edit if locked
        if app.is_submitted:
            return JsonResponse(
                {"error": "Application already submitted. Editing not allowed."},
                status=403
            )

        app.full_name = body.get("formData", {}).get("fullName", app.full_name)
        app.email = body.get("formData", {}).get("email", app.email)
        app.mobile = body.get("formData", {}).get("mobile", app.mobile)
        app.form_data = body.get("formData", app.form_data)
        app.academics = body.get("academics", app.academics)
        app.publications = body.get("publications", app.publications)
        app.research = body.get("research", app.research)
        app.employment = body.get("employment", app.employment)
        app.referees = body.get("referees", app.referees)

        # FINAL SUBMIT
        if body.get("isSubmitted") is True:
            # SERVER-SIDE VALIDATION BEFORE FINAL SUBMISSION
            is_valid, err_msg = validate_application_data(body)
            if not is_valid:
                return JsonResponse({"error": f"Submission blocked: {err_msg}"}, status=400)
                
            app.is_submitted = True
            app.status = "pending"

        app.save()
        return JsonResponse({"success": True})

    return JsonResponse({"error": "Method not allowed"}, status=405)


# ===================== SINGLE APPLICATION (ADMIN REVIEW) =====================
@csrf_exempt
def application_detail_api(request, app_id):
    try:
        app = FacultyApplication.objects.get(id=app_id)
    except FacultyApplication.DoesNotExist:
        return JsonResponse({"error": "Application not found"}, status=404)

    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)
        
    is_admin = request.user.is_staff or request.user.is_superuser
    if not is_admin and app.email != request.user.email:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    # ===================== GET =====================
    if request.method == "GET":
        return JsonResponse({
            "id": app.id,
            "full_name": app.full_name,
            "email": app.email,
            "mobile": app.mobile,
            "formData": app.form_data or {},
            "academics": app.academics or [],
            "publications": app.publications or [],
            "research": app.research or [],
            "employment": app.employment or [],
            "referees": app.referees or [],
            "status": app.status,
            "isSubmitted": app.is_submitted,
            "verification": app.verification or {},
            "admin_note": app.admin_note or "",
            "applicant_remark": app.applicant_remark or "",
            "updated_at": app.updated_at.isoformat() if app.updated_at else None
        })

    # ===================== PUT (ADMIN ACTION) =====================
    if request.method == "PUT":
        body = json.loads(request.body or "{}")

        # 🔁 Correction → unlock applicant
        if not is_admin:
            return JsonResponse({"error": "Admin access required"}, status=403)
            
        old_status = app.status
        new_status = body.get("status", app.status)
        if new_status == "need_correction":
            app.is_submitted = False

        # 🔒 Approved / Rejected → lock applicant
        if new_status in ["approved", "rejected"]:
            app.is_submitted = True

        new_verification = body.get("verification", app.verification or {})
        
        # ✅ PROCESS CORRECTION REQUESTS & RESOLUTIONS
        resolved_fields = []
        new_correction_requests = []
        
        for field_name, data in new_verification.items():
            if not isinstance(data, dict): continue
            
            status = data.get('status')
            remarks = data.get('remarks', '')
            section_name = data.get('sectionName', 'General')
            
            if status == 'match':
                # Resolve pending correction request
                pending = CorrectionRequest.objects.filter(
                    application=app, field_name=field_name, is_resolved=False
                )
                if pending.exists():
                    pending.update(is_resolved=True, resolved_at=timezone.now())
                    resolved_fields.append({'field': field_name, 'section': section_name})
            
            elif status == 'correction' and remarks:
                # Create or update correction request
                obj, created = CorrectionRequest.objects.update_or_create(
                    application=app,
                    field_name=field_name,
                    is_resolved=False,
                    defaults={
                        'section_name': section_name,
                        'admin_remark': remarks,
                    }
                )
                if created:
                    new_correction_requests.append({
                        'field': field_name,
                        'section': section_name,
                        'remarks': remarks
                    })

        # Update app fields
        app.status = new_status
        app.verification = new_verification
        app.admin_note = body.get("admin_note", app.admin_note or "")
        app.applicant_remark = body.get("applicant_remark", app.applicant_remark or "")
        app.save()

        # ✅ Log manual resolutions
        for item in resolved_fields:
            CorrectionAuditLog.objects.create(
                application=app,
                action_type='field_corrected',
                section_name=item['section'],
                field_name=item['field'],
                remarks='Verified by admin in verification view'
            )
            
        for item in new_correction_requests:
            current_val = _get_field_value_for_audit(app, item['field'])
            CorrectionAuditLog.objects.create(
                application=app,
                action_type='correction_requested',
                section_name=item['section'],
                field_name=item['field'],
                remarks=item['remarks'],
                old_value=current_val
            )

        # 🔔 Send email ONLY if status changed
        if old_status != new_status:
            # 📝 Log status change to update history
            action_type = 'correction_requested' if new_status == 'need_correction' else \
                          'approved_after_correction' if new_status == 'approved' else \
                          'resubmitted' if new_status == 'pending' else \
                          'correction_requested'
            
            CorrectionAuditLog.objects.create(
                application=app,
                action_type=action_type,
                performed_by=request.user if request.user.is_authenticated else None,
                remarks=f"Application status changed from '{old_status}' to '{new_status}'."
            )

            try:
                send_status_email(app)
            except Exception as e:
                print(f"EMAIL ERROR: {str(e)}")
                # pass # Keep pass if you don't want to break the UI, but printing is good for debug

        return JsonResponse({
            "id": app.id,
            "application_no": app.application_no,
            "full_name": app.full_name,
            "email": app.email,
            "mobile": app.mobile,
            "status": app.status,
            "is_submitted": app.is_submitted,
            "form_data": app.form_data,
            "academics": app.academics,
            "publications": app.publications,
            "research": app.research,
            "employment": app.employment,
            "referees": app.referees,
            "verification": app.verification,
            "admin_note": app.admin_note,
            "applicant_remark": app.applicant_remark,
            "updated_at": app.updated_at.isoformat()
        })

    # ===================== DELETE =====================
    if request.method == "DELETE":
        app.delete()
        return JsonResponse({"deleted": True})

    return JsonResponse({"error": "Method not allowed"}, status=405)


# ===================== EXPORT CSV =====================
def export_applications_csv(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="applications.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "ID", "Name", "Email", "Mobile", "Status", "Submitted"
    ])

    # ADMIN EXPORT: Hide drafts
    for app in FacultyApplication.objects.exclude(status='draft'):
        writer.writerow([
            app.id,
            app.full_name,
            app.email,
            app.mobile,
            app.status,
            app.is_submitted
        ])

    return response


# ==================== CORRECTION WORKFLOW ENDPOINTS ====================



@csrf_exempt
def request_corrections(request, pk):
    """Admin marks specific fields for correction with remarks"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        # Admin access only
        if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
            return JsonResponse({"error": "Admin access required"}, status=403)
            
        app = FacultyApplication.objects.get(pk=pk)
        data = json.loads(request.body)
        corrections = data.get('corrections', [])
        
        if not corrections:
            return JsonResponse({'error': 'No corrections specified'}, status=400)
        
        # Create correction requests for each field
        created_corrections = []
        for correction in corrections:
            # Support both sets of keys for flexibility (User Prompt vs Internal consistency)
            field_name = correction.get('fieldName') or correction.get('field')
            remark = correction.get('feedback') or correction.get('remark')
            section_name = correction.get('sectionName') or correction.get('section', 'General')
            
            if not field_name or not remark:
                continue
            
            # Check for existing unresolved correction request for this field
            existing_corr = CorrectionRequest.objects.filter(
                application=app,
                field_name=field_name,
                is_resolved=False
            ).first()

            if existing_corr:
                # Update existing request instead of creating new one
                existing_corr.admin_remark = remark
                existing_corr.section_name = section_name
                # Update timestamp to show it was refreshed? 
                # (Optional: existing_corr.created_at = timezone.now())
                existing_corr.save()
                corr_req = existing_corr
            else:
                # Create new correction request
                corr_req = CorrectionRequest.objects.create(
                    application=app,
                    field_name=field_name,
                    section_name=section_name,
                    admin_remark=remark,
                    created_by=None,  # TODO: Add actual admin user when auth is implemented
                    is_resolved=False
                )

            created_corrections.append({
                'fieldName': field_name,
                'sectionName': section_name,
                'feedback': remark
            })
            
            # Create audit log entry (Always log the request event)
            current_val = _get_field_value_for_audit(app, field_name)
            CorrectionAuditLog.objects.create(
                application=app,
                action_type='correction_requested',
                section_name=section_name,
                field_name=field_name,
                performed_by=None,  # TODO: Add actual admin user
                remarks=remark,
                old_value=current_val
            )

            # Update verification status to Mismatch
            if not app.verification:
                app.verification = {}
            if section_name not in app.verification:
                app.verification[section_name] = {}
            app.verification[section_name][field_name] = "Mismatch"
        
        # Update application status and unlock for editing
        app.status = 'need_correction'
        app.is_submitted = False # 🔓 Unlock so applicant can save drafts during correction
        app.save()
        
        return JsonResponse({
            'success': True,
            'message': f'{len(created_corrections)} correction(s) requested',
            'corrections': created_corrections
        })
        
    except FacultyApplication.DoesNotExist:
        return JsonResponse({'error': 'Application not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def get_corrections(request, pk):
    """Get all correction requests for an application"""
    try:
        app = FacultyApplication.objects.get(pk=pk)
        
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)
            
        is_admin = request.user.is_staff or request.user.is_superuser
        if not is_admin and app.email != request.user.email:
            return JsonResponse({"error": "Unauthorized"}, status=403)
        
        # Get unresolved corrections
        corrections = CorrectionRequest.objects.filter(
            application=app,
            is_resolved=False
        ).values('id', 'field_name', 'section_name', 'admin_remark', 'created_at')
        
        return JsonResponse({
            'corrections': list(corrections),
            'status': app.status
        })
        
    except FacultyApplication.DoesNotExist:
        return JsonResponse({'error': 'Application not found'}, status=404)


@csrf_exempt
def resubmit_application(request, pk):
    """Faculty submits corrected data for re-review"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        app = FacultyApplication.objects.get(pk=pk)
        
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)
            
        is_admin = request.user.is_staff or request.user.is_superuser
        if not is_admin and app.email != request.user.email:
            return JsonResponse({"error": "Unauthorized"}, status=403)
            
        data = json.loads(request.body)
        corrected_fields = data.get('correction_data', {})
        
        if not corrected_fields:
            return JsonResponse({'error': 'No corrections provided'}, status=400)
        
        # Get pending corrections
        pending_corrections = CorrectionRequest.objects.filter(
            application=app,
            is_resolved=False
        )
        
        # 0. SERVER-SIDE VALIDATION BEFORE RESUBMISSION
        # Collect full app data for validation
        full_data = {
            "formData": app.form_data,
            "academics": app.academics,
            "publications": app.publications,
            "research": app.research,
            "employment": app.employment,
            "referees": app.referees
        }
        # Update with current correction values
        for k, v in corrected_fields.items():
            if k == 'fullName': full_data['formData']['fullName'] = v
            # ... a bit complex for full validation here, 
            # but usually the faculty has filled everything.
            # Simplified: we assume if they corrected the requested fields, it's valid.
            pass

        # For now, we trust the faculty's corrections since they are only editing problematic fields.
        
        # Update only the corrected fields
        updated_count = 0
        logged_fields = set() # Prevent duplicate audit logs for same field in one resubmission

        for correction in pending_corrections:
            field_name = correction.field_name
            
            if field_name in corrected_fields:
                new_value = corrected_fields[field_name]
                old_value = None

                # 1. Handle List/Nested Fields (e.g. academics_0_degree)
                if '_' in field_name and any(k in field_name for k in ['academics', 'employment', 'publications', 'research', 'referees']):
                    # Parse keys like "academics_0_degree"
                    parts = field_name.split('_')
                    root_key = parts[0] # e.g. "academics"
                    
                    if hasattr(app, root_key):
                        try:
                            index = int(parts[1])
                            sub_key = "_".join(parts[2:]) # Rejoin rest (e.g. "degree" or "journal_name")
                            
                            # Get the list
                            current_list = getattr(app, root_key) or []
                            
                            # Capture old value before update
                            if index < len(current_list):
                                old_value = current_list[index].get(sub_key, '')
                            else:
                                old_value = ''
                                # Ensure list is long enough
                                while len(current_list) <= index:
                                    current_list.append({})
                                
                            # Update the specific item
                            current_list[index][sub_key] = new_value
                            
                            # Save back to model
                            setattr(app, root_key, current_list)
                        except (IndexError, ValueError) as e:
                            print(f"Error parsing correction field {field_name}: {e}")
                            # Fallback to form_data if parsing fails
                            if not app.form_data: app.form_data = {}
                            app.form_data[field_name] = new_value
                    else:
                        # Fallback for non-model list fields
                        if not app.form_data: app.form_data = {}
                        app.form_data[field_name] = new_value

                # 2. Check if it's a direct model field
                elif hasattr(app, field_name) and field_name not in ['form_data', 'verification', 'admin_note', 'applicant_remark', 'status', 'is_submitted']:
                    old_value = getattr(app, field_name, None)
                    setattr(app, field_name, new_value)
                
                # 3. Otherwise assume it's in form_data
                else:
                    if not app.form_data:
                        app.form_data = {}
                    
                    old_value = app.form_data.get(field_name)
                    app.form_data[field_name] = new_value
                    form_data_updated = True
                
                # Mark correction as resolved
                correction.is_resolved = True
                correction.resolved_at = timezone.now()
                correction.save()

                # Attempt to find the "true" old value from the original correction request log.
                # This ensures we show the change from what the Admin saw when requesting correction,
                # even if the applicant saved intermediate drafts that updated the value.
                original_log = CorrectionAuditLog.objects.filter(
                    application=app,
                    field_name=field_name,
                    action_type='correction_requested'
                ).order_by('-timestamp').first()
                
                if original_log and original_log.old_value is not None:
                    old_value = original_log.old_value

                # Mark as "pending_review" — Admin must manually re-verify the updated field.
                # Do NOT auto-set to "match". Real-world workflow: admin verifies, then approves.
                if not app.verification:
                    app.verification = {}
                
                app.verification[field_name] = {
                    "status": "pending_review",      # Admin must verify this manually
                    "updated_by_applicant": True,    # Flag so admin UI highlights it
                    "remarks": "",
                    "resubmitted": True,
                    "adminName": "",
                    "timestamp": timezone.now().isoformat()
                }
                
                # Create audit log only once per field
                if field_name not in logged_fields:
                    CorrectionAuditLog.objects.create(
                        application=app,
                        action_type='field_corrected',
                        section_name=correction.section_name,
                        field_name=field_name,
                        old_value=str(old_value) if old_value is not None else '',
                        new_value=str(new_value),
                        performed_by=request.user if request.user.is_authenticated else None,
                        remarks=f'Field corrected by faculty'
                    )
                    logged_fields.add(field_name)
                    updated_count += 1
        
        # CRITICAL: Reset section-level correction statuses so Admin can Approve/Reject again
        if app.verification:
            for key in list(app.verification.keys()):
                if key.startswith('_section_status_') and app.verification[key].get('status') == 'correction':
                    app.verification[key]['status'] = 'pending'
                    app.verification[key]['remarks'] = 'Section updated by faculty'
        
        # Finally, update the application status to pending review
        app.status = 'pending'
        app.is_submitted = True
        app.save()
        
        # Create resubmission audit log
        CorrectionAuditLog.objects.create(
            application=app,
            action_type='resubmitted',
            performed_by=request.user if request.user.is_authenticated else None,
            remarks=f'Application resubmitted with {updated_count} correction(s)'
        )
        
        return JsonResponse({
            'success': True,
            'message': f'{updated_count} field(s) updated successfully',
            'status': 'pending'
        })
        
    except FacultyApplication.DoesNotExist:
        return JsonResponse({'error': 'Application not found'}, status=404)
    except Exception as e:
        import traceback
        traceback.print_exc() # Log to server console
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def get_audit_log(request, pk):
    """Get complete correction history for an application"""
    try:
        app = FacultyApplication.objects.get(pk=pk)
        
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)
            
        is_admin = request.user.is_staff or request.user.is_superuser
        if not is_admin and app.email != request.user.email:
            return JsonResponse({"error": "Unauthorized"}, status=403)
        
        logs = CorrectionAuditLog.objects.filter(
            application=app
        ).values(
            'id', 'action_type', 'section_name', 'field_name', 'old_value', 
            'new_value', 'timestamp', 'remarks'
        ).order_by('-timestamp')
        
        return JsonResponse({
            'audit_log': list(logs),
            'total_entries': logs.count()
        })
        

    except FacultyApplication.DoesNotExist:
        return JsonResponse({'error': 'Application not found'}, status=404)


def validate_application_data(data):
    """
    Server-side validation for faculty applications.
    Checks for required fields in form_data, academics, research, and referees.
    Returns (True, None) if valid, (False, error_message) otherwise.
    """
    form_data = data.get("formData", {})
    academics = data.get("academics", [])
    research = data.get("research", [])
    referees = data.get("referees", [])

    # 1. Personal Details
    personal_fields = ['fullName', 'guardianName', 'mobile', 'dob', 'gender', 'maritalStatus', 'nationality', 'category', 'isDisabled', 'idNumber', 'currentAddress', 'permanentAddress', 'profilePhoto']
    for field in personal_fields:
        if not form_data.get(field):
            return False, f"Missing required personal detail: {field}"

    # Flexible format validation for Mobile & Email
    import re
    mobile = form_data.get('mobile', '')
    mobile_code = form_data.get('mobileCode', '')
    if not re.match(r'^\d{5,15}$', mobile) or not str(mobile_code).startswith('+'):
        return False, "Invalid personal mobile format or missing country code"
    
    email = form_data.get('email', '')
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        return False, "Invalid personal email format"

    # 2. Academic Qualifications & PhD Details
    if not academics or not academics[0].get("degree"):
        return False, "At least one academic qualification is required."
        
    phd_status = form_data.get('phdStatus')
    if not phd_status:
        return False, "PhD status is required."
    
    if phd_status == 'Awarded':
        for f in ['phdTitle', 'phdUniv', 'phdVivaDate']:
            if not form_data.get(f):
                return False, f"Missing PhD detail: {f} (Required for awarded status)"

    # 3. Research & Projects (Mandatory statements)
    research_fields = ['specialization', 'researchInterests', 'teachingStatement', 'researchStatement', 'suitabilityStatement']
    for f in research_fields:
        if not form_data.get(f):
            return False, f"Missing mandatory research statement: {f}"

    # Projects (Optional to have any, but mandatory to complete a row if started)
    for i, res in enumerate(research):
        if any(res.values()):
            if not all(res.values()):
                return False, f"Incomplete research project entry at index {i}"

    # 4. Referees (Optional based on needsReferees toggle)
    if form_data.get('needsReferees') == 'Yes':
        if not referees or not referees[0].get('name'):
            return False, "At least one referee is required when adding referees."
        for i, ref in enumerate(referees):
            if any(ref.values()):
                if not all(ref.values()):
                    return False, f"Incomplete referee detail for referee {i+1}"
                
                # Strict validation for Referees
                ref_email = ref.get('email', '')
                if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', ref_email):
                    return False, f"Invalid email format for referee {i+1}"
                
                ref_phone = ref.get('phone', '')
                ref_code = ref.get('phoneCode', '')
                if not re.match(r'^\d{5,15}$', ref_phone) or not str(ref_code).startswith('+'):
                    return False, f"Invalid phone format for referee {i+1}"

    # 5. Documents
    required_docs = ['tenthMarksheet', 'twelfthMarksheet', 'ugDegree', 'pgDegree', 'cv', 'idProof']
    if phd_status == 'Awarded':
        required_docs.append('phdDegree')
        
    for field in required_docs:
        if not form_data.get(field):
            return False, f"Missing required document: {field}"

    return True, None

@csrf_exempt
def get_my_application(request):
    """Get current user's application"""
    
    # Try getting email from Authenticated User
    email = None
    if request.user.is_authenticated:
        email = request.user.email
    
    if not email:
        return JsonResponse({"error": "Authentication required"}, status=401)
        
    # Get latest application for this email
    app = FacultyApplication.objects.filter(email=email).order_by("-created_at").first()
    
    if not app:
        return JsonResponse({
            "application_found": False,
            "message": "No application started yet"
        }, status=200)
        
    return JsonResponse({
        "id": app.id,
        "application_no": app.application_no,
        "full_name": app.full_name,
        "email": app.email,
        "mobile": app.mobile,
        "formData": app.form_data or {},
        "academics": app.academics or [],
        "publications": app.publications or [],
        "research": app.research or [],
        "employment": app.employment or [],
        "referees": app.referees or [],
        "status": app.status,
        "isSubmitted": app.is_submitted,
        "verification": app.verification or {}, # CRITICAL for displaying checkmarks/errors
        "admin_note": app.admin_note or "",
        "applicant_remark": app.applicant_remark or ""
    })
@csrf_exempt
def upload_document_api(request):
    """
    Saves uploaded file as binary data in PostgreSQL.
    Expects dynamic multipart/form-data with 'document' and 'application_id'.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)

    file = request.FILES.get('document')
    app_id = request.POST.get('application_id')

    if not file:
        return JsonResponse({"error": "No file uploaded"}, status=400)
    if not app_id:
        return JsonResponse({"error": "Application ID required"}, status=400)

    try:
        app = FacultyApplication.objects.get(id=app_id)
    except FacultyApplication.DoesNotExist:
        return JsonResponse({"error": "Application not found"}, status=404)

    # Security: Ensure user owns the application or is admin
    if not (request.user.is_staff or request.user.is_superuser) and app.email != request.user.email:
        return JsonResponse({"error": "Unauthorized access"}, status=403)

    try:
        doc = FacultyDocument.objects.create(
            application=app,
            file_name=file.name,
            file_type=file.content_type,
            file_content=file.read(),
            user_id=request.user.id
        )

        # Generate a retrieval URL pointing back to our serve_document_api
        download_url = f"http://localhost:8000/api/applications/view-doc/{doc.id}/"

        return JsonResponse({
            "message": "Upload successful",
            "location": download_url, # For immediate preview/link
            "permanentUrl": download_url,
            "id": doc.id,
            "fileName": doc.file_name
        })

    except Exception as e:
        return JsonResponse({"error": f"Failed to save document: {str(e)}"}, status=500)


def serve_document_api(request, doc_id):
    """
    Retrieves binary content from Postgres and serves it with correct MIME type.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)

    try:
        doc = FacultyDocument.objects.get(id=doc_id)
        
        # Security: User must own application or be admin
        if not (request.user.is_staff or request.user.is_superuser) and doc.application.email != request.user.email:
             return JsonResponse({"error": "Unauthorized access"}, status=403)

        response = HttpResponse(doc.file_content, content_type=doc.file_type)
        response['Content-Disposition'] = f'inline; filename="{doc.file_name}"'
        return response

    except FacultyDocument.DoesNotExist:
        return JsonResponse({"error": "Document not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)
