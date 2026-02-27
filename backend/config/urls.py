from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
from faculty_applications.api_views import serve_document_api

def home(request):
    return HttpResponse("Backend running")

urlpatterns = [
    path('', home),
    path('admin/', admin.site.urls),

    # Favicon and Browser-specific silencers
    path('favicon.ico', lambda r: HttpResponse(status=204)),
    path('.well-known/appspecific/com.chrome.devtools.json', lambda r: HttpResponse(status=204)),

    # LOGIN API
    path('api/', include('accounts.urls')),

    # APPLICATION API
    path('api/applications/', include('faculty_applications.api_urls')),

    # Legacy alias — old documents were saved with /api/view-doc/<id>/ URL
    path('api/view-doc/<int:doc_id>/', serve_document_api),
]
