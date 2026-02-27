from django.urls import path
from .api_views import applications_api, update_application_status, application_detail_api, get_my_application
from .api_views import export_applications_csv, upload_document_api, serve_document_api
from .api_views import request_corrections, get_corrections, resubmit_application, get_audit_log


urlpatterns = [
    path("", applications_api),
    path("me/", get_my_application),
    path("<int:app_id>/", application_detail_api),
    path("<int:pk>/status/", update_application_status),
    path("export/", export_applications_csv),
    
    # Document storage endpoints
    path("upload-doc/", upload_document_api),
    path("view-doc/<int:doc_id>/", serve_document_api),
    
    # Correction workflow endpoints
    path("<int:pk>/request-corrections/", request_corrections),
    path("<int:pk>/corrections/", get_corrections),
    path("<int:pk>/resubmit/", resubmit_application),
    path("<int:pk>/audit-log/", get_audit_log),
    path("<int:pk>/audit_log/", get_audit_log), # Alias for backward compatibility/caching
]