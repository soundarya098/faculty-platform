from django.db import models
import json
from django.contrib.auth import authenticate, login
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
import string
import secrets


@csrf_exempt
def login_api(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "POST request required"},
            status=400
        )

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse(
            {"error": "Invalid JSON"},
            status=400
        )

    username = data.get("username", "").strip().lower()
    password = data.get("password", "").strip() # ✅ Automatically trim whitespace

    if not username or not password:
        return JsonResponse(
            {"error": "username and password required"},
            status=400
        )

    user = authenticate(username=username, password=password)

    if user is None:
        # Fallback: Check if username passed is actually an email in the system
        User = get_user_model()
        try:
            ext_user = User.objects.filter(email__iexact=username).first()
            if ext_user:
                user = authenticate(username=ext_user.username, password=password)
        except Exception:
            pass

    if user is None:
        # --- ENHANCED DIAGNOSTICS ---
        User = get_user_model()
        u_obj = User.objects.filter(models.Q(username=username) | models.Q(email=username)).first()
        
        if u_obj:
            print(f"DEBUG LOGIN: User '{username}' found. Password trim-fix is active. Authentication still failed.")
        else:
            print(f"DEBUG LOGIN: User '{username}' NOT found in database.")
            
        return JsonResponse(
            {"error": "Invalid email or password"},
            status=401
        )

    login(request, user)

    return JsonResponse({
        "message": "Login successful",
        "username": user.username,
        "is_staff": user.is_staff,
        "is_superuser": user.is_superuser,
        "must_reset_password": getattr(user, 'must_reset_password', False),
        "onboarding_status": getattr(user, 'onboarding_status', 'active')
    })

import json
from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import EmailOTP
import random

User = get_user_model()

# ===================== EMAIL HELPER =====================
def get_email_template(title, content_lines, action_url=None, action_text="Login to Portal"):
    """
    Generates a professional HTML email template.
    """
    body_content = "".join([f"<p style='margin-bottom: 12px;'>{line}</p>" for line in content_lines])
    
    button_html = ""
    if action_url:
        button_html = f"""
        <div style="text-align: center; margin: 30px 0;">
            <a href="{action_url}" style="background-color: #0d6efd; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; font-family: sans-serif;">
                {action_text}
            </a>
            <p style="margin-top: 10px; font-size: 12px; color: #6c757d;">
                Or paste this link: <a href="{action_url}">{action_url}</a>
            </p>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eee; border-radius: 10px; }}
            .header {{ background-color: #f8f9fa; padding: 20px; text-align: center; border-radius: 10px 10px 0 0; border-bottom: 3px solid #0d6efd; }}
            .content {{ padding: 30px 20px; }}
            .footer {{ text-align: center; font-size: 12px; color: #aaa; margin-top: 30px; border-top: 1px solid #eee; padding-top: 20px; }}
            .highlight {{ background-color: #e9ecef; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #0d6efd; }}
            strong {{ color: #000; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2 style="margin:0; color: #0d6efd;">University Faculty Portal</h2>
            </div>
            <div class="content">
                <h3 style="margin-top: 0;">{title}</h3>
                {body_content}
                
                {button_html}
                
                <p>Security Note: Please change your password immediately after logging in.</p>
            </div>
            <div class="footer">
                &copy; {timezone.now().year} University Administration. All rights reserved.<br>
                This is an automated message, please do not reply directly.
            </div>
        </div>
    </body>
    </html>
    """

# ===================== INVITE API =====================
@csrf_exempt
def invite_user(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    email = data.get("email", "").strip().lower()
    full_name = data.get("full_name", "").strip()

    if not email:
        return JsonResponse({"error": "Email is required"}, status=400)

    # ✅ AUTO-GENERATE PASSWORD (12 chars for more entropy)
    User = get_user_model()
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(secrets.choice(chars) for _ in range(12))

    # ✅ SAFELY CHECK IF USER EXISTS
    if User.objects.filter(username__iexact=email).exists():
        return JsonResponse({"error": "User with this email already exists"}, status=400)

    # Split name into first and last
    name_parts = full_name.split(' ', 1)
    first_name = name_parts[0]
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    if not first_name:
        first_name = email.split('@')[0].replace('.', ' ').title()

    # ✅ CREATE USER WITH REAL-WORLD ONBOARDING FLAGS
    # FORCE role='faculty' and is_staff=False as per requirements
    try:
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role='faculty' 
        )
        user.is_staff = False
        user.is_superuser = False
        user.onboarding_status = 'invited'
        user.must_reset_password = True
        user.save()

        # ✅ SEND HTML EMAIL
        login_url = f"{settings.FRONTEND_URL}/login"
        
        greeting = f"Hi {first_name}," if first_name else "Welcome!"
        
        content = [
            f"{greeting} You have been invited to join the Faculty Recruitment Portal.",
            "Your account has been created and is ready for activation.",
            "Please use the following temporary credentials to log in (you will be asked to change your password on first login):"
        ]
        
        credentials_box = f"""
        <div class='highlight'>
            <strong>User Email:</strong> {email}<br>
            <strong>Temporary Password:</strong> {password}
        </div>
        """
        
        html_msg = get_email_template(
            title="Invitation to Faculty Portal",
            content_lines=content + [credentials_box],
            action_url=login_url,
            action_text="Login to Portal"
        )

        send_mail(
            subject="🚀 Invitation to Faculty Portal",
            message=f"You have been invited. Login at {login_url} with password: {password}", # Fallback
            html_message=html_msg,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[email],
            fail_silently=False
        )
        return JsonResponse({"message": "Invite sent successfully"})
    except Exception as e:
        return JsonResponse({"error": f"Failed to create user or send email: {str(e)}"}, status=500)

# ... (Previous code for invite_user up to end of file is replaced below to cover bulk and resend)

# Since I need to replace bulk and resend too, I'll continue the replacement block covering them all.

@csrf_exempt
def forced_password_reset(request):
   # ... (Keeping existing implementation, it's fine, but let's confirm I don't break it by overwriting)
   # The tool call replaces a block. I should be careful.
   # I will just replace invite_user and bulk and resend logic. 
   # But `forced_password_reset` is in between.
   # I'll include it in the replacement to be safe and ensure continuity.
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    email = data.get("email")
    new_password = data.get("new_password")

    if not email or not new_password:
        return JsonResponse({"error": "Email and new password required"}, status=400)

    user = User.objects.filter(username=email).first()
    if not user:
        return JsonResponse({"error": "User not found"}, status=404)

    user.set_password(new_password)
    user.must_reset_password = False
    
    if getattr(user, 'onboarding_status', None) == 'invited':
        user.onboarding_status = 'active'
    
    user.save()

    return JsonResponse({"message": "Password updated successfully. You can now login."})


# ===================== OTP AUTH =====================
# ... (Leaving OTP auth as is, skipping it in replacement range if possible. 
# Wait, invite_user is at line 61. bulk_create_users is at 327. resend_invitation is at 482.
# This range is too big. I should do multiple replacements.)

# Let's replace `invite_user` first.

@csrf_exempt
def forced_password_reset(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    email = data.get("email")
    new_password = data.get("new_password")

    if not email or not new_password:
        return JsonResponse({"error": "Email and new password required"}, status=400)

    user = User.objects.filter(username=email).first()
    if not user:
        return JsonResponse({"error": "User not found"}, status=404)

    # ✅ UPDATE PASSWORD & STATUS
    user.set_password(new_password)
    user.must_reset_password = False
    
    # If they were 'invited', now they are 'active'
    if getattr(user, 'onboarding_status', None) == 'invited':
        user.onboarding_status = 'active'
    
    user.save()

    return JsonResponse({"message": "Password updated successfully. You can now login."})


# ===================== OTP AUTH =====================
import random
from django.utils import timezone
from datetime import timedelta
from .models import EmailOTP
from django.contrib.auth import get_user_model

User = get_user_model() # Ensure we use the right user model

@csrf_exempt
def send_otp_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email", "").strip().lower()
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not email:
        return JsonResponse({"error": "Email required"}, status=400)

    # Check if user already exists
    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "User with this email already exists. Please login."}, status=400)

    # Generate OTP
    otp = str(random.randint(100000, 999999))
    
    # Save OTP
    EmailOTP.objects.create(email=email, otp=otp)

    # Send Email
    sender_display = f"Faculty Recruitment Portal <{settings.EMAIL_HOST_USER}>"
    subject = f"Verification Code: {otp} (Faculty Portal)"
    
    # HTML Content
    content_lines = [
        "Welcome to the Faculty Recruitment Portal!",
        f"Your verification code is: <strong>{otp}</strong>",
        "This code is valid for 10 minutes."
    ]
    html_content = get_email_template(
        title="Email Verification",
        content_lines=content_lines
    )
    
    text_content = f"Your verification code is: {otp}\n\nValid for 10 minutes."

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=sender_display,
            to=[email]
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=False)
        return JsonResponse({"message": "OTP sent successfully"})
    except Exception as e:
        return JsonResponse({"error": f"Failed to send email: {str(e)}"}, status=500)


@csrf_exempt
def verify_otp_signup_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email", "").strip().lower()
        otp = data.get("otp", "").strip()
        password = data.get("password")
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not email or not otp or not password:
        return JsonResponse({"error": "Email, OTP and Password required"}, status=400)

    # Verify OTP
    # Check last 10 mins
    time_threshold = timezone.now() - timedelta(minutes=10)
    
    valid_otp = EmailOTP.objects.filter(
        email=email, 
        otp=otp, 
        created_at__gte=time_threshold
    ).order_by('-created_at').first()

    if not valid_otp:
        return JsonResponse({"error": "Invalid or expired OTP"}, status=400)

    # Create User
    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "User already exists"}, status=400)

    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        role='faculty',
        is_staff=False,
        is_superuser=False
    )
    
    # Cleanup OTPs
    EmailOTP.objects.filter(email=email).delete()

    # Auto Login
    login(request, user)

    return JsonResponse({
        "message": "Signup successful",
        "username": user.username,
        "role": user.role
    })


# ===================== PASSWORD RESET =====================

@csrf_exempt
def send_reset_otp_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email", "").strip().lower()
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not email:
        return JsonResponse({"error": "Email required"}, status=400)

    # Check if user exists
    if not User.objects.filter(email=email).exists():
        return JsonResponse({"error": "No account found with this email."}, status=404)

    # Generate OTP
    otp = str(random.randint(100000, 999999))
    
    # Save OTP
    EmailOTP.objects.create(email=email, otp=otp)

    # Send Email
    sender_display = f"Faculty Portal Support <{settings.EMAIL_HOST_USER}>"
    subject = f"Reset Code: {otp} (Faculty Portal)"
    
    # HTML Content
    content_lines = [
        "A password reset was requested for your account.",
        f"Your password reset code is: <strong>{otp}</strong>",
        "This code is valid for 10 minutes.",
        "If you did not request this, please ignore this email."
    ]
    html_content = get_email_template(
        title="Password Reset Request",
        content_lines=content_lines
    )
    
    text_content = f"Your password reset code is: {otp}\n\nValid for 10 minutes."

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=sender_display,
            to=[email]
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=False)
        return JsonResponse({"message": "Password reset OTP sent successfully"})
    except Exception as e:
        return JsonResponse({"error": f"Failed to send reset email: {str(e)}"}, status=500)


@csrf_exempt
def verify_reset_otp_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email", "").strip().lower()
        otp = data.get("otp", "").strip()
        new_password = data.get("password")
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not email or not otp or not new_password:
        return JsonResponse({"error": "Email, OTP and New Password are required"}, status=400)

    # Verify OTP
    time_threshold = timezone.now() - timedelta(minutes=10)
    
    valid_otp = EmailOTP.objects.filter(
        email=email, 
        otp=otp, 
        created_at__gte=time_threshold
    ).order_by('-created_at').first()

    if not valid_otp:
        return JsonResponse({"error": "Invalid or expired OTP"}, status=400)

    # Update Password
    try:
        user = User.objects.get(email=email)
        user.set_password(new_password)
        user.save()
        
        # Cleanup OTPs
        EmailOTP.objects.filter(email=email).delete()
        
        return JsonResponse({"message": "Password updated successfully! You can now login."})
    except User.DoesNotExist:
        return JsonResponse({"error": "User no longer exists"}, status=404)
@csrf_exempt
def bulk_create_users(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    mode = request.POST.get('mode', 'save') # 'preview' or 'save'
    if 'file' not in request.FILES:
        print("BULK UPLOAD ERROR: No file in request.FILES")
        return JsonResponse({"error": "No file uploaded. Please ensure you select a CSV file."}, status=400)

    csv_file = request.FILES['file']
    if not csv_file.name.lower().endswith('.csv'):
        print(f"BULK UPLOAD ERROR: Invalid file type {csv_file.name}")
        return JsonResponse({"error": "Selected file must be a .csv file."}, status=400)

    import io
    import csv
    import string
    import secrets

    decoded_file = csv_file.read().decode('utf-8')
    io_string = io.StringIO(decoded_file)
    reader = csv.DictReader(io_string)

    preview_data = []
    success_count = 0
    failure_report = []
    emails_in_batch = set()

    for row_idx, row in enumerate(reader, start=1):
        full_name = row.get('Full Name', '').strip()
        email = row.get('Email', '').strip().lower()

        errors = []
        if not email: 
            errors.append("Email is mandatory")

        # ✅ CHECK FOR DUPLICATES IN THIS BATCH
        if email:
            if email in emails_in_batch:
                errors.append(f"Duplicate email '{email}' found in this CSV file")
            emails_in_batch.add(email)

            # ✅ CHECK AGAINST DATABASE CASE-INSENSITIVELY
            if User.objects.filter(username__iexact=email).exists():
                errors.append(f"User with email '{email}' already registered in system")

        if not full_name:
            # Derive name from email if missing
            full_name = email.split('@')[0].replace('.', ' ').replace('_', ' ').title()

        row_data = {
            "row_id": row_idx,
            "full_name": full_name,
            "role": 'faculty', # Hardcode to faculty as per requirement
            "email": email,
            "errors": errors,
            "is_valid": len(errors) == 0
        }

        if mode == 'preview':
            preview_data.append(row_data)
            continue

        if not row_data["is_valid"]:
            failure_report.append({"row": row_idx, "name": full_name, "error": "; ".join(errors)})
            continue

        # ✅ STEP 3: PROCESS (GENERATE PASSWORD & SEND MAIL)
        chars = string.ascii_uppercase + string.ascii_lowercase + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(chars) for _ in range(12))

        try:
            # Create User with Onboarding Status
            # STRICTLY FORCE role='faculty', is_staff=False, is_superuser=False
            new_user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                role='faculty', 
                is_staff=False,
                is_superuser=False,
                first_name=full_name.split()[0] if full_name.split() else "",
                last_name=" ".join(full_name.split()[1:]) if len(full_name.split()) > 1 else ""
            )
            new_user.onboarding_status = 'invited'
            new_user.must_reset_password = True
            new_user.save()
            # Dispatch Activation Email
            try:
                login_url = f"{settings.FRONTEND_URL}/login"
                
                content = [
                    f"Dear {full_name},",
                    "You have been invited to join the University Faculty Portal."
                ]
                
                content.extend([
                    "Your account is ready for activation.",
                    "Please use the temporary credentials below to access the portal:"
                ])
                
                credentials_box = f"""
                <div class='highlight'>
                    <strong>User Email:</strong> {email}<br>
                    <strong>Temporary Password:</strong> {password}
                </div>
                """
                
                html_msg = get_email_template(
                    title="Welcome to University Faculty Portal",
                    content_lines=content + [credentials_box],
                    action_url=login_url,
                    action_text="Login to Portal"
                )
                
                send_mail(
                    subject="🚀 Welcome to University Faculty Portal",
                    message=f"Welcome! Login at {login_url} with password: {password}",
                    html_message=html_msg,
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[email],
                    fail_silently=False
                )
            except Exception as e:
                print(f"SMTP Error for {email}: {str(e)}")

            success_count += 1
        except Exception as e:
            failure_report.append({"row": row_idx, "name": full_name, "error": str(e)})

    if mode == 'preview':
        return JsonResponse({"preview": preview_data})

    return JsonResponse({
        "success_count": success_count,
        "failure_count": len(failure_report),
        "failures": failure_report
    })

@csrf_exempt
def toggle_user_status(request, user_id):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "POST": return JsonResponse({"error": "POST required"}, status=405)
    try:
        user = User.objects.get(id=user_id)
        user.is_active = not user.is_active
        # Ensure it reflects in their accessibility but keep onboarding status same
        user.save()
        status_label = "Enabled" if user.is_active else "Disabled"
        return JsonResponse({"success": True, "is_active": user.is_active, "message": f"Account {status_label} successfully."})
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)

@csrf_exempt
def resend_invitation(request, user_id):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    import secrets
    import string

    try:
        user = User.objects.get(id=user_id)
        
        # ✅ REAL-WORLD CHECK: Don't resend if already active (security risk to reset password)
        if getattr(user, 'onboarding_status', 'invited') == 'active':
             return JsonResponse({"error": "User account already active. Cannot resend invitation."}, status=400)

        # ✅ GENERATE NEW TEMPORARY PASSWORD
        chars = string.ascii_uppercase + string.ascii_lowercase + string.digits + "!@#$%^&*"
        new_temp_password = ''.join(secrets.choice(chars) for _ in range(12))
        
        user.set_password(new_temp_password)
        user.must_reset_password = True
        user.onboarding_status = 'invited'
        user.save()

        # ✅ DISPATCH EMAIL
        try:
            login_url = f"{settings.FRONTEND_URL}/login"
            
            content = [
                f"Dear {user.first_name if user.first_name else 'Faculty Member'},",
                "A new invitation has been requested for your faculty account.",
                "Updated Login Details:"
            ]
            
            credentials_box = f"""
            <div class='highlight'>
                <strong>User Email:</strong> {user.email}<br>
                <strong>Temporary Password:</strong> {new_temp_password}
            </div>
            """
            
            html_msg = get_email_template(
                title="Faculty Account - New Activation Credentials",
                content_lines=content + [credentials_box],
                action_url=login_url,
                action_text="Login to Account"
            )

            send_mail(
                subject="🔄 Faculty Account - New Activation Credentials",
                message=f"New credentials for {user.email}. Login at {login_url} with password: {new_temp_password}",
                html_message=html_msg,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=False
            )
            return JsonResponse({"success": True, "message": "New invitation credentials sent to faculty member."})
        except Exception as mail_err:
            return JsonResponse({"error": f"Failed to send email: {str(mail_err)}"}, status=500)

    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)

@csrf_exempt
def faculty_list_api(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    # Only show faculty, not admins
    users = User.objects.filter(role='faculty').order_by('-date_joined')
    data = []
    for u in users:
        # Better name handling: Use names if present, otherwise split email or use username
        display_name = f"{u.first_name} {u.last_name}".strip()
        if not display_name:
            display_name = u.username.split('@')[0].replace('.', ' ').title()

        data.append({
            "id": u.id,
            "full_name": display_name,
            "email": u.email,
            "department": getattr(u, 'department', 'Administration'), # Default if missing
            "designation": getattr(u, 'designation', 'Faculty Member'), # Default if missing
            "status": u.onboarding_status,
            "is_active": u.is_active
        })
    return JsonResponse(data, safe=False)

@csrf_exempt
def update_faculty_details(request, user_id):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return JsonResponse({"error": "Admin access required"}, status=403)
        
    if request.method != "PUT":
        return JsonResponse({"error": "PUT method required"}, status=405)

    try:
        data = json.loads(request.body)
        user = User.objects.get(id=user_id)
        
        # ✅ UPDATE FIELDS
        user.department = data.get("department", user.department)
        user.designation = data.get("designation", user.designation)
        
        # Also update names if provided for better management
        if "full_name" in data:
            names = data.get("full_name", "").split(" ", 1)
            user.first_name = names[0]
            user.last_name = names[1] if len(names) > 1 else ""
            
        user.save()

        # ✅ SYNC NAME CHANGE TO APPLICATION
        from django.apps import apps
        from django.utils import timezone
        try:
            FacultyApplication = apps.get_model('faculty_applications', 'FacultyApplication')
            CorrectionRequest = apps.get_model('faculty_applications', 'CorrectionRequest')
            
            new_name = f"{user.first_name} {user.last_name}".strip() or user.username
            apps_to_sync = FacultyApplication.objects.filter(email=user.email)
            
            for app in apps_to_sync:
                app.full_name = new_name
                
                # Auto-resolve name correction in FLAT verification structure
                if isinstance(app.verification, dict) and 'fullName' in app.verification:
                    v_data = app.verification['fullName']
                    if isinstance(v_data, dict) and v_data.get('status') == 'mismatch':
                        app.verification['fullName'].update({
                            "status": "match",
                            "remarks": "Synced from management view update",
                            "adminName": "System (Sync)",
                            "timestamp": timezone.now().isoformat()
                        })
                
                app.save()
                
                # Resolve pending CorrectionRequest
                CorrectionRequest.objects.filter(
                    application=app,
                    field_name='fullName',
                    is_resolved=False
                ).update(is_resolved=True, resolved_at=timezone.now())

        except Exception as sync_err:
            print(f"Sync error: {sync_err}") # Non-blocking for the user update
            print(f"Sync error: {sync_err}") # Non-blocking for the user update
        
        return JsonResponse({
            "success": True, 
            "message": "Faculty details updated successfully",
            "full_name": f"{user.first_name} {user.last_name}".strip() or user.username
        })
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
