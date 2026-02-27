from django.shortcuts import render, get_object_or_404, redirect
from .models import FacultyApplication

def application_list(request):
    applications = FacultyApplication.objects.all().order_by('-created_at')
    return render(request, 'admin/application_list.html', {
        'applications': applications
    })


def application_detail(request, app_id):
    application = get_object_or_404(FacultyApplication, id=app_id)

    # Auto mark as SEEN
    if application.status == 'pending':
        application.status = 'seen'
        application.save()

    return render(request, 'admin/application_detail.html', {
        'application': application
    })


def update_status(request, app_id, status):
    application = get_object_or_404(FacultyApplication, id=app_id)
    application.status = status
    application.save()
    return redirect('application_detail', app_id=app_id)

from django.http import JsonResponse

def applications_api(request):
    applications = FacultyApplication.objects.all().order_by('-created_at')

    data = []
    for app in applications:
        data.append({
            "id": app.id,
            "name": app.full_name,
            "email": app.email,
            "status": app.status,
            "applied_at": app.created_at,
        })

    return JsonResponse(data, safe=False)

