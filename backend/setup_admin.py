import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model

def setup_admin():
    User = get_user_model()
    admin_email = "gmsoundarya8@gmail.com"
    admin_password = "admin123"

    print(f"Setting up master admin: {admin_email}...")
    
    # 1. Ensure master admin exists and is correctly configured
    user, created = User.objects.get_or_create(email=admin_email, defaults={
        'username': admin_email,
        'role': 'admin',
        'is_staff': True,
        'is_superuser': True,
        'must_reset_password': False,
        'onboarding_status': 'active'
    })

    user.set_password(admin_password)
    user.role = 'admin'
    user.is_staff = True
    user.is_superuser = True
    user.must_reset_password = False
    user.onboarding_status = 'active'
    user.save()

    if created:
        print(f"Master admin created successfully.")
    else:
        print(f"Master admin updated successfully.")

    # 2. Identify and remove other admin accounts
    # Any user with role='admin' or is_staff=True or is_superuser=True that is NOT the master email
    other_admins = User.objects.exclude(email=admin_email).filter(
        django.db.models.Q(role='admin') | 
        django.db.models.Q(is_staff=True) | 
        django.db.models.Q(is_superuser=True)
    )

    admin_count = other_admins.count()
    if admin_count > 0:
        print(f"Found {admin_count} other admin/staff accounts. Deleting...")
        for other in other_admins:
            print(f"Deleting admin account: {other.email}")
            other.delete()
    else:
        print("No other admin accounts found.")

    print("Admin setup complete.")

if __name__ == "__main__":
    setup_admin()
