from django.urls import path
from . import views # Changed to import 'views' module directly
from .views import invite_user, login_api, send_otp_api, verify_otp_signup_api # This line will be removed or modified

urlpatterns = [
    path('login/', views.login_api), # Changed to use views.login_api
    path('invite-user/', views.invite_user), # Changed to use views.invite_user
    path('send-otp/', views.send_otp_api), # Changed to use views.send_otp_api
    path('verify-otp-signup/', views.verify_otp_signup_api),
    path('send-reset-otp/', views.send_reset_otp_api),
    path('verify-reset-otp/', views.verify_reset_otp_api),
    path('bulk-create-users/', views.bulk_create_users),
    path('faculty-list/', views.faculty_list_api),
    path('toggle-user/<int:user_id>/', views.toggle_user_status),
    path('resend-invite/<int:user_id>/', views.resend_invitation),
    path('forced-password-reset/', views.forced_password_reset),
    path('edit-faculty/<int:user_id>/', views.update_faculty_details),
]
