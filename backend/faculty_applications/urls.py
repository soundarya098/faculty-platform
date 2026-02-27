
from django.urls import path
from . import views 

urlpatterns = [
    # HTML (admin)
    path('', views.application_list, name='application_list'),
    path('<int:app_id>/', views.application_detail, name='application_detail'),
    path('<int:app_id>/status/<str:status>/', views.update_status),

    # API
    path('api/', views.applications_api),
]
